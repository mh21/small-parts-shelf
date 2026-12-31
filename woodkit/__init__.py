"""The woodworking kit: the machinery a parametric design builds on.

The design (shelf/) imports the kit and keeps only its content — its
parameters, guards, generators, sheets, cut list. The kit carries:

- woodkit.contract: the parameter-contract runners (with_overrides,
  checked) — a design binds its own derive/check into the checked
  entry point.
- woodkit.steps: the step gateway (StepSequence, @part_steps) and the
  geometry conventions — every part a generator yielding one (label,
  shape) state per bench step behind the gateway, one STEP_MODELS
  registry per design.
- woodkit.numbers: fmt, the artifacts' number language — the echo and
  the sheet labels share one shortest form.
- woodkit.drafting: Sheet — the true-scale projection, the annotation
  layers (dims, leaders, centerlines, notes), the SVG export
  conventions, and the font pin.
- woodkit.render: the boot-pose render plumbing — HOME (the pose the
  viewer boots and Resets to) and the deterministic tcv screenshot.
- woodkit.testing: the test patterns — the gateway meta-test scan, the
  regeneration element-set pins, the labels-vs-fields check, and the
  renderer-coverage companion.

A design's cut list is data: a tree of frozen dataclasses
(cut_list(p, d)) rendered to the console text (render(cut) ->
list[str]); the field-list pattern holds the sheet labels to it and
the renderer-coverage companion holds the renderer to it.
"""
