"""Tests for the viewer export: the plate split, the written tree, the
version counter."""

import json
import struct
from pathlib import Path

import pytest

import export_viewer as ev
import model as m


@pytest.fixture(scope="module")
def built():
    p, d = m.checked(m.Params())
    return p, d, ev.viewer_parts(p, d)


def test_plates_split_out(built):
    p, _, parts = built
    names = [name for name, _ in parts]
    expected = [
        "side-left", "side-right", "plate-left", "plate-right",
        "bottom", "top", "pane", *[f"box-{k}" for k in range(1, p.rows + 1)],
    ]
    assert sorted(names) == sorted(expected)
    assert len(names) == len(expected)


def test_plate_leaves_are_the_hanger_plates(built):
    p, d, parts = built
    by_name = dict(parts)
    for side in ("left", "right"):
        assert by_name[f"plate-{side}"].volume == pytest.approx(
            m.hanger_plate(p, d).volume
        )


def test_manifest_colors_are_the_model_palette(built):
    _, _, parts = built
    by_name = dict(parts)
    palette = {
        "side-left": "#cd853f",  # Peru boards
        "plate-left": "#c0c0c0",  # Silver plates
        "pane": "#deb887",  # BurlyWood pane
        "box-1": "#4682b4",  # SteelBlue boxes
    }
    for name, hexcolor in palette.items():
        assert ev._hex(by_name[name].color) == hexcolor


def _triangles(path: Path) -> int:
    """The triangle count from a binary STL header, size cross-checked."""
    data = path.read_bytes()
    (count,) = struct.unpack("<I", data[80:84])
    assert len(data) == 84 + 50 * count, f"{path.name}: not a whole binary STL"
    return count


def test_export_writes_the_tree(tmp_path, built):
    _, _, parts = built
    manifest, version = ev.export(parts, out_dir=tmp_path)
    assert version == 1
    assert len(manifest["parts"]) == len(parts)
    for part in manifest["parts"]:
        stl = tmp_path / part["file"]
        assert _triangles(stl) > 0
        assert part["visible"] is True
        assert part["color"].startswith("#") and len(part["color"]) == 7
    assert (tmp_path / "viewer.html").read_bytes() == ev.HTML.read_bytes()
    assert json.loads((tmp_path / "version.json").read_text()) == {"version": 1}
    # a second export bumps the counter the viewer polls
    _, version2 = ev.export(parts, out_dir=tmp_path)
    assert version2 == 2
