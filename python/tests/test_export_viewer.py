"""Tests for the viewer export: the plate split, the explode offsets,
the written tree, the version counter."""

import json
import struct
from pathlib import Path

import pytest

import model as m
import model_steps as ms
from shelf_viewer import export_viewer as ev


@pytest.fixture(scope="module")
def built():
    p, d = m.checked(m.Params())
    return p, d, ev.viewer_parts(p, d)


def test_plates_split_out(built):
    p, _, parts = built
    names = [name for name, _, _ in parts]
    expected = [
        "side-left", "side-right", "plate-left", "plate-right",
        "bottom", "top", "pane", *[f"box-{k}" for k in range(1, p.rows + 1)],
    ]
    assert sorted(names) == sorted(expected)
    assert len(names) == len(expected)


def test_plate_leaves_are_the_hanger_plates(built):
    p, d, parts = built
    by_name = {name: leaves for name, *leaves in parts}
    for side in ("left", "right"):
        assert by_name[f"plate-{side}"][0].volume == pytest.approx(
            ms.hanger_plate_steps(p, d).final.volume
        )


def test_manifest_colors_are_the_model_palette(built):
    _, _, parts = built
    by_name = {name: leaves for name, *leaves in parts}
    palette = {
        "side-left": "#cd853f",  # Peru boards
        "plate-left": "#c0c0c0",  # Silver plates
        "pane": "#deb887",  # BurlyWood pane
        "box-1": "#4682b4",  # SteelBlue boxes
    }
    for name, hexcolor in palette.items():
        assert ev._hex(by_name[name][0].color) == hexcolor


def test_explode_offsets_follow_the_assembly_paths(built):
    """Every offset is axis-aligned — the model explodes each part
    along its own removal axis — pointing the documented way (sides and
    plates outward on X, bottom -Z, top +Z, boxes +Y, pane -Y), with a
    uniform magnitude (the model's single explode displacement)."""
    p, _, parts = built
    directions = {
        "side-left": (-1, 0, 0), "plate-left": (-1, 0, 0),
        "side-right": (1, 0, 0), "plate-right": (1, 0, 0),
        "bottom": (0, 0, -1), "top": (0, 0, 1),
        "pane": (0, -1, 0),
        **{f"box-{k}": (0, 1, 0) for k in range(1, p.rows + 1)},
    }
    magnitudes = []
    for name, asm, exp in parts:
        comps = ev._offset(asm, exp)
        nonzero = [c for c in comps if abs(c) > 1e-6]
        assert len(nonzero) == 1, f"{name}: offset not axis-aligned: {comps}"
        axis = comps.index(nonzero[0])
        assert nonzero[0] * directions[name][axis] > 0, (
            f"{name}: offset points the wrong way: {comps}"
        )
        magnitudes.append(abs(nonzero[0]))
    assert min(magnitudes) > 0
    assert min(magnitudes) == pytest.approx(max(magnitudes))


def test_manifest_orders_the_sidebar(tmp_path, built):
    """The manifest lists the parts in the sidebar's reading order —
    carcass boards, hanger hardware, boxes by level — and the order
    fields agree with the array positions."""
    p, _, parts = built
    manifest, _ = ev.export(parts, out_dir=tmp_path)
    names = [part["name"] for part in manifest["parts"]]
    assert names == [
        "side-left", "side-right", "bottom", "top", "pane",
        "plate-left", "plate-right",
        *[f"box-{k}" for k in range(1, p.rows + 1)],
    ]
    assert [part["order"] for part in manifest["parts"]] == list(range(len(names)))
    assert [part["group"] for part in manifest["parts"]] == (
        ["Carcass"] * 5 + ["Hardware"] * 2 + ["Boxes"] * p.rows
    )


def test_unknown_part_has_no_silent_order():
    """A part the key function doesn't know fails loudly instead of
    landing in an arbitrary order."""
    with pytest.raises(ValueError, match="no sidebar group"):
        ev._sidebar_key("mystery-part")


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
        assert len(part["explode_offset"]) == 3
    assert (tmp_path / "viewer.html").read_bytes() == ev.HTML.read_bytes()
    assert json.loads((tmp_path / "version.json").read_text()) == {"version": 1}
    for d in manifest["drawings"]:
        assert (tmp_path / d["file"]).exists()
    # a second export bumps the counter the viewer polls
    _, version2 = ev.export(parts, out_dir=tmp_path)
    assert version2 == 2


def test_export_copies_present_drawings(tmp_path):
    """Only generated sheets are copied, each under its own name; the
    manifest lists exactly what landed."""
    src = tmp_path / "renders"
    src.mkdir()
    (src / "py-side-drawing.svg").write_text("<svg/>")
    (src / "py-deck-drawing.svg").write_text("<svg/>")
    entries = ev._export_drawings(tmp_path, renders_dir=src)
    assert [e["name"] for e in entries] == ["side", "deck"]
    assert (tmp_path / "drawings" / "side.svg").read_text() == "<svg/>"
    assert not (tmp_path / "drawings" / "pane.svg").exists()


def test_drawing_table_names_real_sheets():
    """The table's filenames must match what make py-drawings writes —
    a typo silently drops a sheet from the viewer."""
    renders = ev.REPO / "renders"
    if not any((renders / f).exists() for f in ev.DRAWINGS.values()):
        pytest.skip("shop drawings not generated (run make py-drawings)")
    for f in ev.DRAWINGS.values():
        assert (renders / f).exists(), f"{f} missing from renders/"
