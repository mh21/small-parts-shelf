"""The committed shop drawings regenerate identically.

drawings/*.svg are repo artifacts: make drawings rewrites them from the
model. This suite rebuilds every sheet in-process and compares the
fresh SVG against the committed file by ELEMENT SET — the multiset of
(tag, attributes) pairs of every XML element. Byte comparison is too
strict: build123d's ExportSVG writes glyph outlines in set-iteration
order, which varies between runs; the element multiset is invariant
under that reordering.
"""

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
