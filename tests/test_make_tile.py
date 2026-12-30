"""A tile is always an opaque square of the size CrateDigger wants."""

from __future__ import annotations

from pathlib import Path

import make_tile
from PIL import Image


def test_a_transparent_wide_logo_is_centered_on_the_background(tmp_path: Path) -> None:
    source, target = tmp_path / "wide.png", tmp_path / "new" / "logo.png"
    logo = Image.new("RGBA", (900, 300), (0, 0, 0, 0))
    logo.paste((255, 0, 0, 255), (300, 100, 600, 200))
    logo.save(source)
    args = [str(source), str(target), "--background", "#0000FF"]
    assert make_tile.main(args) == 0
    tile = Image.open(target)
    assert (tile.size, tile.mode) == ((550, 550), "RGB")
    assert tile.getpixel((275, 275)) == (255, 0, 0)
    assert tile.getpixel((275, 30)) == tile.getpixel((10, 275)) == (0, 0, 255)


def test_a_solid_square_only_gets_the_right_size() -> None:
    tile = make_tile.make_tile(Image.new("RGB", (800, 800), "red"), "#0000FF")
    assert tile.size == (550, 550)
    assert tile.getpixel((0, 0)) == (255, 0, 0)


def test_unusable_files_are_reported(tmp_path: Path) -> None:
    source, target = tmp_path / "a.png", tmp_path / "logo.png"
    source.write_text("no image")
    assert make_tile.main([str(source), str(target)]) == 1
    Image.new("RGBA", (9, 9), (0, 0, 0, 0)).save(source)
    assert make_tile.main([str(source), str(target)]) == 1
    assert not target.exists()
