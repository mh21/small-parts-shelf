"""The test patterns a design's suite builds on.

- The meta-test: scan_part_constructors drives every part constructor
  in a steps module and requires the immutable StepSequence — an
  undecorated generator escapes the gateway and is rejected, not
  passed by convention. part_constructors also cross-checks the
  module's public *_steps constructors against its STEP_MODELS
  registry, so a constructor cannot exist outside it (and vice versa).
- The regeneration pins: element_set reads an SVG as the multiset of
  (tag, attributes) pairs — build123d's ExportSVG writes glyph
  outlines in set-iteration order, which varies between runs, so byte
  comparison is too strict and the element multiset is the invariant.
- The background pin: assert_background holds the white background
  rect Sheet.write() injects — present, covering the viewBox exactly,
  first child of the svg root (behind all ink), with the sheet's 1:1
  relations intact.
- The field-list pattern: a design's cut list is data (frozen
  dataclasses) and its sheet labels carry the same numbers —
  assert_labels_carry_fields holds them together, each field path's
  formatted value demanded verbatim among the labels' number tokens,
  with no value recomputed from the parameters on either side.
- The renderer-coverage companion: assert_renderer_covers requires
  every number the spec carries to reach the rendered lines, so a
  renderer that drops a line or a routing pass fails.
"""

import re
import types
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import fields, is_dataclass

from woodkit import numbers
from woodkit.steps import StepSequence


# --- the meta-test ---


def part_constructors(module) -> dict:
    """The module's part constructors per the naming convention: every
    public *_steps callable except the part_steps gateway factory,
    cross-checked against the STEP_MODELS registry so a constructor
    cannot exist outside it (and vice versa)."""
    constructors = {
        name: obj
        for name, obj in vars(module).items()
        if not name.startswith("_")
        and name.endswith("_steps")
        and name != "part_steps"
        and callable(obj)
    }
    registered = set(module.STEP_MODELS.values())
    for name, fn in constructors.items():
        assert fn in registered, f"{name} is not registered in STEP_MODELS"
    for key, fn in module.STEP_MODELS.items():
        assert fn in constructors.values(), (
            f"STEP_MODELS[{key!r}] is not a public *_steps constructor"
        )
    return constructors


def scan_part_constructors(module, p, d) -> None:
    """The meta-test's scan: drive every part constructor and require the
    immutable StepSequence — the public type is never a generator, so
    consumers always get a materialized value."""
    for name, build in part_constructors(module).items():
        result = build(p, d)
        assert isinstance(result, StepSequence), (
            f"{name} returned {type(result).__name__} — an undecorated "
            "generator escapes the gateway"
        )
        assert not isinstance(result, types.GeneratorType), name


# --- the regeneration pins ---


def element_set(path) -> Counter:
    """The multiset of (tag, sorted attributes) pairs of every element."""
    root = ET.parse(path).getroot()
    return Counter(
        (el.tag, tuple(sorted(el.attrib.items()))) for el in root.iter()
    )


def assert_background(path) -> None:
    """The white background Sheet.write() injects: a pure-white rect
    covering the viewBox exactly, first child of the svg root — before
    the exporter's flip group, so it paints behind every layer of ink.
    The root's width/height still equal the viewBox extents in
    millimetres: the rect adds an element and touches no attribute, so
    the 1:1 print property stays pinned."""
    root = ET.parse(path).getroot()
    first = root[0]
    # the root's xmlns prefixes every parsed tag — compare local names
    tag = first.tag.rsplit("}", 1)[-1]
    assert tag == "rect" and first.attrib.get("fill") == "#ffffff", (
        f"{path}: the svg root's first child is not the white background"
    )
    box = root.attrib["viewBox"].split()
    assert [first.attrib[k] for k in ("x", "y", "width", "height")] == box, (
        f"{path}: the background does not cover the viewBox exactly"
    )
    assert root.attrib["width"] == f"{box[2]}mm", f"{path}: not true-scale"
    assert root.attrib["height"] == f"{box[3]}mm", f"{path}: not true-scale"


# --- the field-list pattern ---


def field_value(spec, path):
    """The value at a field path like ("boards", 0, "length")."""
    for step in path:
        spec = spec[step] if isinstance(step, int) else getattr(spec, step)
    return spec


def assert_labels_carry_fields(name, labels, spec, fields) -> None:
    """The sheet's labels and the cut list agree as data: every field
    path's formatted value appears verbatim among the labels' number
    tokens — the annotation layer cannot drift from the cut list while
    the committed sheets regenerate consistently."""
    label_tokens = numbers.tokens(labels)
    for path in fields:
        value = numbers.fmt(field_value(spec, path))
        assert value in label_tokens, (
            f"{name}: the cut list's {path} ({value}) is missing from the"
            " labels — the drawing and the cut list disagree"
        )


def assert_renderer_covers(spec, lines) -> None:
    """Every number the spec carries reaches the rendered lines: the
    numeric fields through their formatted forms, the digits inside the
    string fields (the pass sentences) as written — a renderer that
    drops a line or a pass fails here."""
    rendered = numbers.tokens(lines)
    for value in sorted(_spec_numbers(spec)):
        assert value in rendered, (
            f"the renderer never prints {value} — the cut list carries a"
            " number the rendered text drops"
        )


def _spec_numbers(spec) -> set[str]:
    """Every number the spec tree carries, as the renderer prints it."""
    out = set()
    for leaf in _leaves(spec):
        if isinstance(leaf, bool):
            continue
        if isinstance(leaf, (int, float)):
            out.add(numbers.fmt(leaf))
        elif isinstance(leaf, str):
            out.update(numbers.tokens([leaf]))
    return out


def _leaves(obj):
    if is_dataclass(obj) and not isinstance(obj, type):
        for f in fields(obj):
            yield from _leaves(getattr(obj, f.name))
    elif isinstance(obj, (tuple, list)):
        for item in obj:
            yield from _leaves(item)
    else:
        yield obj
