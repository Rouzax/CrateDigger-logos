"""Turn a logo into the square image this collection uses.

A logo with transparency, or one that is not square, is centered on a background
color. A square picture without transparency only gets the right size.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageColor

# CrateDigger treats wider images as a photo and stretches them across the poster.
SIZE = 550


def make_tile(image: Image.Image, background: str, fill: float = 0.84) -> Image.Image:
    """Return *image* as an opaque square; *fill* is the part the logo may take."""
    rgba = image.convert("RGBA")
    solid = rgba.getchannel("A").getextrema() == (255, 255)
    if solid and rgba.width == rgba.height:
        return rgba.convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    box = rgba.getchannel("A").getbbox()
    if box is None:
        raise ValueError("the image is completely transparent")
    logo = rgba.crop(box)
    scale = SIZE * fill / max(logo.size)
    logo = logo.resize(
        (max(1, round(logo.width * scale)), max(1, round(logo.height * scale))),
        Image.Resampling.LANCZOS,
    )
    tile = Image.new("RGBA", (SIZE, SIZE), ImageColor.getrgb(background))
    tile.alpha_composite(logo, ((SIZE - logo.width) // 2, (SIZE - logo.height) // 2))
    return tile.convert("RGB")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="the logo you have (not SVG)")
    parser.add_argument("target", type=Path, help="places/<short-name>/logo.png")
    parser.add_argument("--background", default="#000000", help="default: black")
    args = parser.parse_args(argv)
    try:
        with Image.open(args.source) as image:
            tile = make_tile(image, args.background)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        print(f"{args.source}: {error}", file=sys.stderr)
        return 1
    args.target.parent.mkdir(parents=True, exist_ok=True)
    tile.save(args.target, optimize=True)
    print(f"{args.target}: written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
