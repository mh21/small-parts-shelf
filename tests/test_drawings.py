"""The committed shop drawings regenerate identically.

drawings/*.svg are repo artifacts: make drawings rewrites them from the
model. This suite rebuilds every sheet in-process and compares the
fresh SVG against the committed file by ELEMENT SET — the multiset of
(tag, attributes) pairs of every XML element. Byte comparison is too
strict: build123d's ExportSVG writes glyph outlines in set-iteration
order, which varies between runs; the element multiset is invariant
under that reordering.

The dimension labels also carry the echo's cut list: each sheet's
labels must contain the numbers the model's echo prints for that part,
so the annotation layer cannot drift from the cut list while the
committed sheets regenerate consistently.
"""

import re
import xml.etree.ElementTree as ET
from collections import Counter

import pytest

from shelf import drawings
from shelf import model as m
from viewer import server


def _element_set(path) -> Counter:
    """The multiset of (tag, sorted attributes) pairs of every element."""
    root = ET.parse(path).getroot()
    return Counter(
        (el.tag, tuple(sorted(el.attrib.items()))) for el in root.iter()
    )


@pytest.mark.parametrize("name", sorted(drawings.SHEETS))
def test_regenerating_reproduces_the_committed_sheet(name, tmp_path):
    committed = drawings.OUT / f"{name}.svg"
    assert committed.exists(), f"{committed} missing — run make drawings"
    p, d = m.checked(m.Params())
    fresh = tmp_path / f"{name}.svg"
    drawings.SHEETS[name](p, d).write(fresh)
    fresh_set, committed_set = _element_set(fresh), _element_set(committed)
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


# --- the labels carry the echo's cut list ---


# The echo fragments whose numbers a sheet's labels must carry, as
# value-free patterns over echo()'s lines. The sheets' labels and the
# echo are two spellings of one model: the element-set pins above hold
# the committed sheets stable, and this table holds their annotation
# layer CORRECT — a label that drifts from the cut list fails here even
# when the committed SVG regenerates consistently. The patterns carry no
# values, so a model change that moves a number moves both sides; an
# echo line that loses or renames its numbers breaks the pattern match.
# The joinery callouts and hole positions are the drill inventory, which
# the echo does not print; the table covers the cut dimensions it does.
ECHO_FRAGMENTS = {
    "side": [
        r"^side boards: 2 x (\S+) x (\S+) x",  # board height, depth
        r"^slit: (\S+) tall x \S+ deep, (\S+) mm pitch, first cheek at Z = (\S+);",
        r"^back notch: \S+ deep x (\S+) wide",  # the notch's width across the face
        r"rebate starts at Z = (\S+)",
    ],
    "side-rear": [
        r"^side boards: 2 x (\S+) x \S+ x (\S+)$",  # board height, stock thickness
        r"^back notch: (\S+) deep",
        r"rebate starts at Z = (\S+)",
    ],
    "deck": [
        r"^deck boards: 2 x (\S+) x (\S+) x",  # board width, depth
        r"^back notch: \S+ deep x (\S+) wide",
    ],
    "pane": [
        r"^back pane: (\S+) wide below the step, (\S+) above, step (\S+)"
        r" from the bottom edge, (\S+) tall",
        r"^back notch: (\S+) deep",  # the step-corner cut's width
    ],
}


def _label_numbers(labels) -> set[str]:
    """Every numeric token in the labels, as the sheets format them."""
    out = set()
    for label in labels:
        out.update(re.findall(r"\d+(?:\.\d+)?", label))
    return out


def _assert_labels_carry_the_echo(name, labels, p, d) -> None:
    """The sheet's labels and the echo agree as data: every number the
    echo prints in this sheet's fragments appears verbatim among the
    sheet's labels."""
    numbers = _label_numbers(labels)
    lines = m.echo(p, d)
    for pattern in ECHO_FRAGMENTS[name]:
        matches = [match for line in lines if (match := re.search(pattern, line))]
        assert len(matches) == 1, f"the echo no longer prints {pattern!r} exactly once"
        for value in matches[0].groups():
            assert value in numbers, (
                f"{name}: the echo prints {value} where no label carries it"
                " — the drawing and the cut list disagree"
            )


@pytest.mark.parametrize("name", sorted(drawings.SHEETS))
def test_labels_carry_the_echo_cut_list(name):
    """The sheet's dimension labels equal the echo's values for the same
    quantities: parity between the drawings' annotation layer and the
    cut list, checked as data on both sides (the labels parsed from the
    built sheet, the numbers parsed from echo()'s text) with no value
    recomputed from the parameters."""
    p, d = m.checked(m.Params())
    _assert_labels_carry_the_echo(name, drawings.SHEETS[name](p, d).labels, p, d)


def test_the_parity_check_fires_on_a_drifted_label(monkeypatch):
    """Firing proof: drift the dimension labels off the model's numbers
    and the parity check rejects the sheet — the cross-check is not
    vacuous."""
    p, d = m.checked(m.Params())
    original = drawings._fmt
    monkeypatch.setattr(drawings, "_fmt", lambda v: original(v + 100))
    labels = drawings.SHEETS["pane"](p, d).labels
    with pytest.raises(AssertionError, match="the drawing and the cut list disagree"):
        _assert_labels_carry_the_echo("pane", labels, p, d)
