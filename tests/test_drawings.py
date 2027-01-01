"""The committed shop drawings regenerate identically, and their labels
carry the cut list.

drawings/*.svg are repo artifacts: make drawings rewrites them from the
model. This suite rebuilds every sheet in-process and compares the
fresh SVG against the committed file by ELEMENT SET — the multiset of
(tag, attributes) pairs of every XML element (woodkit.testing.element_set).
Byte comparison is too strict: build123d's ExportSVG writes glyph
outlines in set-iteration order, which varies between runs; the
element multiset is invariant under that reordering.

Every sheet also carries the white background write() injects behind
the ink (ExportSVG emits none) — pinned on the committed artifacts and
on a fresh write: present, covering the viewBox exactly, with the 1:1
print relations intact (woodkit.testing.assert_background).

The dimension labels also carry the cut list: each sheet's labels must
contain the numbers the model's cut list carries for that part — the
field-list pattern (woodkit.testing), both sides read as data with no
value recomputed from the parameters. The renderer-coverage companion
holds the other direction: every number the cut list carries reaches
the rendered echo text, so a renderer that drops a line or a routing
pass fails.
"""

import pytest

from shelf import drawings
from shelf import model as m
from woodkit import drafting
from woodkit import testing as wk
from viewer import server


@pytest.mark.parametrize("name", sorted(drawings.SHEETS))
def test_regenerating_reproduces_the_committed_sheet(name, tmp_path):
    committed = drawings.OUT / f"{name}.svg"
    assert committed.exists(), f"{committed} missing — run make drawings"
    p, d = m.checked(m.Params())
    fresh = tmp_path / f"{name}.svg"
    drawings.SHEETS[name](p, d).write(fresh)
    fresh_set, committed_set = wk.element_set(fresh), wk.element_set(committed)
    assert fresh_set == committed_set, (
        f"{name}: regeneration differs from the committed sheet — "
        "run make drawings and commit the result (or find the drift)"
    )


def test_server_lists_every_committed_sheet():
    """The server's sheet table names exactly what make drawings writes —
    a typo silently drops a sheet from the viewer's Drawings view."""
    assert set(server.DRAWINGS) == set(drawings.SHEETS)
    for name, filename in server.DRAWINGS.items():
        assert filename == f"{name}.svg"
        assert (drawings.OUT / filename).exists()


@pytest.mark.parametrize("name", sorted(drawings.SHEETS))
def test_every_committed_sheet_carries_the_background(name):
    """The background is part of the committed artifacts: present on
    every sheet, covering the viewBox exactly, first child of the root
    (behind all ink)."""
    wk.assert_background(drawings.OUT / f"{name}.svg")


def test_write_injects_the_background(tmp_path):
    """The injection is write()'s contract, independent of the committed
    files: a freshly written sheet carries the background too."""
    p, d = m.checked(m.Params())
    fresh = tmp_path / "pane.svg"
    drawings.SHEETS["pane"](p, d).write(fresh)
    wk.assert_background(fresh)


def test_the_background_pin_fires_without_the_injection(monkeypatch, tmp_path):
    """Firing proof: write() with the injection patched out produces a
    sheet the background pin rejects — the check is not vacuous."""
    monkeypatch.setattr(drafting, "_add_white_background", lambda path: None)
    p, d = m.checked(m.Params())
    fresh = tmp_path / "pane.svg"
    drawings.SHEETS["pane"](p, d).write(fresh)
    with pytest.raises(AssertionError, match="not the white background"):
        wk.assert_background(fresh)


# --- the labels carry the cut list ---


# The cut-list fields whose numbers a sheet's labels must carry, as
# field paths into the CutList tree. The sheets' labels and the cut
# list are two spellings of one model: the element-set pins above hold
# the committed sheets stable, and this table holds their annotation
# layer CORRECT — a label that drifts from the cut list fails here even
# when the committed SVG regenerates consistently. The paths carry no
# values, so a model change that moves a number moves both sides; a
# spec field the renderer stops printing fails the coverage companion
# instead. The joinery callouts and hole positions are the drill
# inventory, which the cut list does not print; the table covers the
# cut dimensions it does.
SHEET_FIELDS = {
    "side": [
        ("boards", 0, "length"), ("boards", 0, "depth"),
        ("slit", "height"), ("slit", "pitch"), ("slit", "first_cheek"),
        ("notch", "width"), ("notch", "rebate_bottom"),
    ],
    "side-rear": [
        ("boards", 0, "length"), ("boards", 0, "thickness"),
        ("notch", "depth"), ("notch", "rebate_bottom"),
    ],
    "deck": [
        ("boards", 1, "length"), ("boards", 1, "depth"),
        ("notch", "width"),
    ],
    "pane": [
        ("pane", "width_below"), ("pane", "width_above"),
        ("pane", "step_from_bottom"), ("pane", "height"),
        ("notch", "depth"),
    ],
}


@pytest.mark.parametrize("name", sorted(drawings.SHEETS))
def test_labels_carry_the_cut_list(name):
    """The sheet's dimension labels equal the cut list's values for the
    same quantities: parity between the drawings' annotation layer and
    the cut list, checked as data on both sides (the labels parsed from
    the built sheet, the fields read from the cut list) with no value
    recomputed from the parameters."""
    p, d = m.checked(m.Params())
    cut = m.cut_list(p, d)
    labels = drawings.SHEETS[name](p, d).labels
    wk.assert_labels_carry_fields(name, labels, cut, SHEET_FIELDS[name])


def test_the_renderer_prints_every_number():
    """The renderer-coverage companion: every number the cut list carries
    reaches the rendered text — the format coverage the field check does
    not provide by itself. A renderer that drops a line or a routing
    pass fails here."""
    p, d = m.checked(m.Params())
    wk.assert_renderer_covers(m.cut_list(p, d), m.echo(p, d))


def test_the_coverage_companion_fires_on_a_dropped_line():
    """Firing proof: a renderer that drops the wall-screw line fails the
    coverage companion — the check is not vacuous."""
    p, d = m.checked(m.Params())
    cut = m.cut_list(p, d)
    dropped = [line for line in m.render(cut) if not line.startswith("wall screws:")]
    with pytest.raises(AssertionError, match="the rendered text drops"):
        wk.assert_renderer_covers(cut, dropped)


def test_the_parity_check_fires_on_a_drifted_label(monkeypatch):
    """Firing proof: drift the dimension labels off the model's numbers
    and the parity check rejects the sheet — the cross-check is not
    vacuous."""
    p, d = m.checked(m.Params())
    original = drawings.fmt
    monkeypatch.setattr(drawings, "fmt", lambda v: original(v + 100))
    labels = drawings.SHEETS["pane"](p, d).labels
    cut = m.cut_list(p, d)
    with pytest.raises(AssertionError, match="the drawing and the cut list disagree"):
        wk.assert_labels_carry_fields("pane", labels, cut, SHEET_FIELDS["pane"])
