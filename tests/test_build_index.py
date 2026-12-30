"""The index builder reports every mistake a contributor can make."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import build_index
import pytest
from PIL import Image
from PIL.PngImagePlugin import PngInfo


def add(
    root: Path,
    slug: str,
    *,
    size: tuple[int, int] | None = (550, 550),
    file: str = "logo.png",
    **fields: Any,
) -> Path:
    folder = root / "places" / slug
    folder.mkdir(parents=True)
    place = {"name": slug.title(), "kind": "festival", "source": "x", **fields}
    (folder / "place.json").write_text(json.dumps(place), encoding="utf-8")
    if size:
        Image.new("RGB", size, "red").save(folder / file, "PNG")
    return folder


def problems(root: Path) -> str:
    return "\n".join(build_index.build(root)[1])


def test_the_index_describes_places_and_editions(tmp_path: Path) -> None:
    folder = add(
        tmp_path, "one", editions={"winter": {"name": "Winter", "source": "x"}}
    )
    (folder / "winter").mkdir()
    Image.new("RGB", (550, 550)).save(folder / "winter" / "logo.webp")
    assert build_index.main([], tmp_path) == 0
    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert index["schema"] == 1
    (place,) = index["places"]
    assert (place["name"], place["kind"], place["color"]) == ("One", "festival", None)
    assert place["logo"]["path"] == "places/one/logo.png"
    assert len(place["logo"]["sha256"]) == 64
    winter = place["editions"][0]["logo"]
    assert (winter["path"], winter["width"]) == ("places/one/winter/logo.webp", 550)
    assert "One Winter" in (tmp_path / "OVERVIEW.md").read_text(encoding="utf-8")


def test_check_changes_nothing_and_notices_an_outdated_index(tmp_path: Path) -> None:
    add(tmp_path, "one")
    assert build_index.main(["--check"], tmp_path) == 1
    assert not (tmp_path / "index.json").exists()
    assert build_index.main([], tmp_path) == 0
    assert build_index.main(["--check"], tmp_path) == 0
    Image.new("RGB", (550, 550), "blue").save(tmp_path / "places/one/logo.png")
    assert build_index.main(["--check"], tmp_path) == 1


def test_nothing_is_written_when_something_is_wrong(tmp_path: Path) -> None:
    add(tmp_path, "one", kind="party")
    assert build_index.main([], tmp_path) == 1
    assert not (tmp_path / "index.json").exists()


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"size": (600, 600)}, "must be 550x550"),
        ({"size": (550, 400)}, "must be 550x550"),
        ({"file": "logo.jpg"}, "is PNG"),
        ({"source": ""}, "no source"),
        ({"color": "red"}, "color must"),
        ({"alias": ["x"]}, "unknown field"),
        ({"aliases": "x"}, "list of names"),
        ({"name": " "}, "has no name"),
        ({"editions": {"Winter": {"name": "Winter"}}}, "use a-z"),
    ],
)
def test_mistakes_are_named(
    tmp_path: Path, fields: dict[str, Any], expected: str
) -> None:
    add(tmp_path, "one", **fields)
    found = problems(tmp_path)
    assert expected in found


def test_a_name_belongs_to_one_place(tmp_path: Path) -> None:
    add(tmp_path, "one", aliases=["TWO"])
    add(tmp_path, "two")
    assert "already used by places/one" in problems(tmp_path)


def test_damaged_files_and_metadata_are_noticed(tmp_path: Path) -> None:
    (add(tmp_path, "one") / "logo.png").write_bytes(b"no image")
    info = PngInfo()
    info.add_itxt("XML:com.adobe.xmp", "made by someone")
    two = add(tmp_path, "two") / "logo.png"
    Image.new("RGB", (550, 550)).save(two, pnginfo=info)
    (add(tmp_path, "three") / "place.json").write_text("{", encoding="utf-8")
    (add(tmp_path, "four") / "extra").mkdir()
    found = problems(tmp_path)
    for text in ("does not open", "metadata", "cannot be read", "not listed"):
        assert text in found


def test_transparency_is_refused_and_a_place_may_wait_for_its_logo(
    tmp_path: Path,
) -> None:
    add(tmp_path, "one", size=None)
    assert problems(tmp_path) == ""
    logo = tmp_path / "places/one/logo.png"
    Image.new("RGBA", (550, 550), (9, 9, 9, 254)).save(logo)
    assert "transparency" in problems(tmp_path)


def test_names_and_colors_come_in_the_format_of_cratedigger(tmp_path: Path) -> None:
    add(
        tmp_path,
        "one",
        aliases=["Uno"],
        color="#112233",
        editions={"winter": {"name": "Winter", "color": "#445566"}, "x": {"name": "X"}},
    )
    add(tmp_path, "two", size=None)
    text = build_index.build(tmp_path)[0]["places.json"]
    assert json.loads(text) == {
        "One": {
            "aliases": ["Uno"],
            "color": "#112233",
            "editions": {"Winter": {"color": "#445566"}, "X": {}},
        },
        "Two": {},
    }
