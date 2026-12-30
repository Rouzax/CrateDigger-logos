"""Check the places folder and write the files made from it.

Run with --check to only report problems and outdated files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote

from make_tile import SIZE
from PIL import Image

SCHEMA = 1
KINDS = ("festival", "venue", "event")
FORMATS = {"png": "PNG", "jpg": "JPEG", "webp": "WEBP"}
MAX_BYTES = 1_000_000
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
PLACE_KEYS = {"name", "kind", "aliases", "color", "source", "editions"}
EDITION_KEYS = {"name", "aliases", "color", "source"}


class Problems(list[str]):
    """Everything that is wrong, so one run reports all of it."""


def read_logo(folder: Path, root: Path, problems: Problems) -> dict[str, Any] | None:
    """Describe the logo in *folder*, or None when it has none."""
    files = sorted(folder.glob("logo.*"))
    if not files:
        return None
    file = files[0]
    where = file.relative_to(root).as_posix()
    if len(files) > 1:
        problems.append(f"{folder.relative_to(root).as_posix()}: more than one logo")
    data = file.read_bytes()
    try:
        with Image.open(file) as image:
            image.load()
            width, height, kind = image.width, image.height, image.format
            opaque = image.convert("RGBA").getchannel("A").getextrema() == (255, 255)
            metadata = {"exif", "xmp", "XML:com.adobe.xmp", "comment"} & set(image.info)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        problems.append(f"{where}: does not open as an image ({error})")
        return None
    if FORMATS.get(file.suffix[1:]) != kind:
        problems.append(f"{where}: is {kind}; use .png, .jpg or .webp to match")
    if (width, height) != (SIZE, SIZE):
        problems.append(f"{where}: is {width}x{height}; must be {SIZE}x{SIZE}")
    if not opaque:
        problems.append(f"{where}: has transparency; use scripts/make_tile.py")
    if len(data) > MAX_BYTES:
        problems.append(f"{where}: larger than {MAX_BYTES // 1000} KB")
    if metadata:
        problems.append(f"{where}: holds metadata ({', '.join(sorted(metadata))})")
    return {
        "path": where,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "width": width,
        "height": height,
    }


def check_fields(
    entry: dict[str, Any], allowed: set[str], where: str, problems: Problems
) -> bool:
    """Check names, color and unknown fields. False when the entry is unusable."""
    for key in sorted(set(entry) - allowed):
        problems.append(f"{where}: unknown field {key!r}")
    aliases = entry.get("aliases", [])
    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(f"{where}: has no name")
        return False
    if not isinstance(aliases, list) or not all(
        isinstance(alias, str) and alias.strip() for alias in aliases
    ):
        problems.append(f"{where}: aliases must be a list of names")
        return False
    color = entry.get("color")
    if color is not None and not (isinstance(color, str) and COLOR.fullmatch(color)):
        problems.append(f"{where}: color must look like #1A2B3C")
    return True


def read_place(
    folder: Path, root: Path, problems: Problems, names: dict[str, str]
) -> dict[str, Any] | None:
    """Read one place with its editions."""
    where = folder.relative_to(root).as_posix()
    if not SLUG.fullmatch(folder.name):
        problems.append(f"{where}: folder names use a-z, 0-9 and single hyphens")
    try:
        place = json.loads((folder / "place.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        problems.append(f"{where}: place.json cannot be read ({error})")
        return None
    if not isinstance(place, dict) or not check_fields(
        place, PLACE_KEYS, where, problems
    ):
        return None
    if place.get("kind") not in KINDS:
        problems.append(f"{where}: kind must be one of {', '.join(KINDS)}")

    def claim(name: str, owner: str) -> None:
        other = names.setdefault(name.casefold(), owner)
        if other != owner:
            problems.append(f"{owner}: the name {name!r} is already used by {other}")

    def entry(
        source: dict[str, Any], own: Path, place_where: str, full_name: str
    ) -> dict[str, Any]:
        for name in (full_name, *source.get("aliases", [])):
            claim(name, place_where)
        logo = read_logo(own, root, problems)
        if logo and not source.get("source"):
            problems.append(f"{place_where}: has a logo but no source")
        return {
            "name": source["name"],
            "aliases": source.get("aliases", []),
            "color": source.get("color"),
            "logo": logo,
        }

    editions = []
    listed = place.get("editions", {})
    if not isinstance(listed, dict):
        problems.append(f"{where}: editions must be an object")
        listed = {}
    for slug, edition in listed.items():
        edition_where = f"{where}/{slug}"
        if not SLUG.fullmatch(slug):
            problems.append(f"{edition_where}: use a-z, 0-9 and single hyphens")
        elif isinstance(edition, dict) and check_fields(
            edition, EDITION_KEYS, edition_where, problems
        ):
            full_name = f"{place['name']} {edition['name']}"
            editions.append(entry(edition, folder / slug, edition_where, full_name))
    for sub in folder.iterdir():
        if sub.is_dir() and sub.name not in listed:
            problems.append(f"{where}/{sub.name}: is not listed under editions")

    result = entry(place, folder, where, place["name"])
    result = {
        "name": result["name"],
        "kind": place.get("kind"),
        **result,
        "editions": editions,
    }
    return result


def build(root: Path) -> tuple[dict[str, str], Problems]:
    """Return the contents of the generated files, and everything that is wrong."""
    problems = Problems()
    names: dict[str, str] = {}
    places = [
        place
        for folder in sorted((root / "places").iterdir())
        if folder.is_dir()
        and (place := read_place(folder, root, problems, names)) is not None
    ]
    index = {"schema": SCHEMA, "places": places}
    return {
        "index.json": json.dumps(index, ensure_ascii=False, indent=1) + "\n",
        "places.json": cratedigger_places(places),
        "OVERVIEW.md": overview(places),
    }, problems


def cratedigger_places(places: list[dict[str, Any]]) -> str:
    """The names and colors in the format of CrateDigger's own places.json."""

    def fields(item: dict[str, Any]) -> dict[str, Any]:
        return {key: item[key] for key in ("aliases", "color") if item[key]}

    result: dict[str, Any] = {}
    for place in sorted(places, key=lambda place: place["name"].casefold()):
        entry = fields(place)
        if place["editions"]:
            entry["editions"] = {e["name"]: fields(e) for e in place["editions"]}
        result[place["name"]] = entry
    return json.dumps(result, ensure_ascii=False, indent=2) + "\n"


def overview(places: list[dict[str, Any]]) -> str:
    """A page that shows every logo."""
    rows = [
        "# Overview",
        "",
        "Made by `scripts/build_index.py`. The logos belong to their owners, see the"
        " [README](README.md#rights).",
        "",
        "| Logo | Name | Color | Also known as |",
        "|---|---|---|---|",
    ]
    for place in places:
        entries = [(place["name"], place)]
        entries += [(f"{place['name']} {e['name']}", e) for e in place["editions"]]
        for name, item in entries:
            logo = item["logo"]
            image = (
                f'<img src="{quote(logo["path"])}" width="120" alt="">'
                if logo
                else f"as {place['name']}"
                if place["logo"]
                else "none yet"
            )
            color = item["color"] or ""
            rows.append(
                f"| {image} | {name} | {color} | {', '.join(item['aliases'])} |"
            )
    return "\n".join(rows) + "\n"


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="change nothing")
    args = parser.parse_args(argv)
    root = root or Path(__file__).resolve().parent.parent
    files, problems = build(root)
    for name, text in files.items():
        target = root / name
        current = target.read_text(encoding="utf-8") if target.exists() else None
        if current == text:
            continue
        if args.check:
            problems.append(f"{name}: outdated, run python scripts/build_index.py")
        elif not problems:
            target.write_text(text, encoding="utf-8", newline="\n")
            print(f"{name}: written")
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
