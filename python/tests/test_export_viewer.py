"""Tests for the viewer export: the plate split, the explode offsets,
the written tree, the version counter, the part-type list."""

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
    # one drive of every step model feeds the placements and the type
    # meshes, exactly as main() does
    finals = {key: build(p, d).final for key, build in ms.STEP_MODELS.items()}
    return p, d, ev.viewer_parts(p, d, finals), list(finals.items())


def test_plates_split_out(built):
    p, _, parts, _ = built
    names = [name for name, _, _ in parts]
    expected = [
        "side-left", "side-right", "plate-left", "plate-right",
        "bottom", "top", "pane", *[f"box-{k}" for k in range(1, p.rows + 1)],
    ]
    assert sorted(names) == sorted(expected)
    assert len(names) == len(expected)


def test_plate_leaves_are_the_hanger_plates(built):
    p, d, parts, _ = built
    by_name = {name: leaves for name, *leaves in parts}
    for side in ("left", "right"):
        assert by_name[f"plate-{side}"][0].volume == pytest.approx(
            ms.hanger_plate_steps(p, d).final.volume
        )


def test_manifest_colors_are_the_model_palette(built):
    _, _, parts, type_finals = built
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
    p, _, parts, _ = built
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
    p, _, parts, type_finals = built
    manifest, _ = ev.export(parts, type_finals, out_dir=tmp_path)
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


def test_manifest_types_list_the_constructions(tmp_path, built):
    """The Part view's type list: one entry per distinct construction in
    the parts' order (the STEP_MODELS registry's keys), each with its
    display label and its own local-frame STL — the static pipeline's
    stand-in for the construction server's step meshes."""
    _, _, parts, type_finals = built
    manifest, _ = ev.export(parts, type_finals, out_dir=tmp_path)
    assert [t["type"] for t in manifest["types"]] == [
        "side", "deck", "pane", "plate", "box",
    ]
    assert [t["label"] for t in manifest["types"]] == [
        "Side board", "Deck board", "Back pane", "Hanger plate", "Box",
    ]
    for entry in manifest["types"]:
        assert entry["file"] == f"parts/type-{entry['type']}.stl"
        assert _triangles(tmp_path / entry["file"]) > 0


def test_manifest_parts_carry_their_type(tmp_path, built):
    """Every instance names its construction (the STEP_MODELS registry
    key), so the viewer can group instances into the type list."""
    _, _, parts, type_finals = built
    manifest, _ = ev.export(parts, type_finals, out_dir=tmp_path)
    for part in manifest["parts"]:
        assert part["type"] == ms.step_model(part["name"])


def test_type_stls_are_the_parts_own_frame(tmp_path, built):
    """The type meshes stand alone in the part's own frame — the side
    board's stock corner at the origin, its height up Z — the same
    geometry the construction server serves as the last step."""
    p, d, parts, type_finals = built
    manifest, _ = ev.export(parts, type_finals, out_dir=tmp_path)
    entry = next(t for t in manifest["types"] if t["type"] == "side")
    data = (tmp_path / entry["file"]).read_bytes()
    (count,) = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + 50 * count, "not a whole binary STL"
    mins, maxs = [float("inf")] * 3, [float("-inf")] * 3
    for i in range(count):
        vals = struct.unpack_from("<12f", data, 84 + 50 * i)
        for t in range(3):
            for c in range(3):
                v = vals[3 + t * 3 + c]
                mins[c] = min(mins[c], v)
                maxs[c] = max(maxs[c], v)
    assert mins == pytest.approx([0, 0, 0], abs=0.1)
    assert maxs == pytest.approx([p.wood, d.depth, d.side_h], abs=0.1)


def test_export_fails_loudly_for_missing_type_final(tmp_path, built):
    """A type the finals don't cover cannot ship silently — the static
    Part view would point at a missing file."""
    _, _, parts, _ = built
    with pytest.raises(KeyError):
        ev.export(parts, [], out_dir=tmp_path)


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
    _, _, parts, type_finals = built
    manifest, version = ev.export(parts, type_finals, out_dir=tmp_path)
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
    _, version2 = ev.export(parts, type_finals, out_dir=tmp_path)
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
