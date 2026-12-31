"""The step gateway: one drive, an immutable result.

Every part is authored as a generator function that yields one
(label, shape) state per construction step, in the bench's order; the
finished part is the last yield. @part_steps materializes the
generator with one list() — the only drive — and returns an immutable
StepSequence: .labels, .shapes, .final (the last yield — the finished
part), len(), and iteration over (label, shape), with the part's
material color on the final shape. Eager materialization and
immutability are API choices, not safety requirements: every part
constructor returns a plain value, never a generator, so consumers
store and share finished states directly.

Authoring rules the gateway carries:

- Rebind, never -=. Each yield snapshots the local variable, and -=
  mutates the shape in place, so every earlier yield holds the same
  object and sees the change: the snapshots alias. `board = board -
  cut` rebinds — the operator returns a fresh shape and the snapshots
  keep theirs.
- The cut solids are named module-level functions in the design's
  steps module (resolved from its namespace at call time, so tests can
  monkeypatch them), and a batch of cuts subtracts as one boolean:
  board - the list of tools.
- The design's steps module exposes a STEP_MODELS registry keyed by
  part name plus a part-name -> key resolver; woodkit.testing's scan
  holds every constructor to the gateway API and the registry wiring.

Geometry conventions:

- MM anchors boxes at the MIN corner — the bench's datum convention:
  heights measure from the bottom edge, depths from the back edge.
- Boolean cuts overshoot the faces they cut by ~1 mm so no coincident
  faces linger in the kernel; the overshoots stay inside voids.
- axis_cylinder places a cylinder's base on the plane and its axis on
  the point (CCM) — plain MIN align would shift the axis off its
  position by the radius.
"""

import functools

from build123d import Align, Color, Cylinder, Shape

MM = Align.MIN  # corner anchoring: heights from the bottom edge, depths from the back edge
CCM = (Align.CENTER, Align.CENTER, Align.MIN)  # axis cylinders: base on the plane, axis on the point


class StepSequence:
    """One part's construction, fully materialized: the bench-step labels,
    the shape at each step, and the finished part. The public type of a
    part constructor — never a generator. Immutable: the state is
    read-only."""

    __slots__ = ("_labels", "_shapes")

    def __init__(self, steps):
        if not steps:
            raise ValueError("a part needs at least one step")
        self._labels = tuple(label for label, _ in steps)
        self._shapes = tuple(shape for _, shape in steps)

    @property
    def labels(self) -> tuple:
        """The bench-step labels, in build order."""
        return self._labels

    @property
    def shapes(self) -> tuple:
        """The construction states, one per label."""
        return self._shapes

    @property
    def final(self) -> Shape:
        """The finished part: the last yield."""
        return self._shapes[-1]

    def __len__(self) -> int:
        return len(self._labels)

    def __iter__(self):
        """Iterate the (label, shape) states."""
        return iter(zip(self._labels, self._shapes))

    def __repr__(self) -> str:
        return f"StepSequence({len(self._labels)} steps, final={type(self._shapes[-1]).__name__})"


def part_steps(color: Color | None = None):
    """Decorate a part's step generator with the API gateway.

    The wrapped constructor materializes its generator with one list()
    and returns the states as an immutable StepSequence, with the part's
    material color on the final shape. Eager materialization and
    immutability are API choices, not safety requirements: every part
    constructor returns a plain value, so consumers store and share
    finished states without driving generator protocol machinery.
    """

    def decorate(generator):
        @functools.wraps(generator)
        def build(p, d) -> StepSequence:
            seq = StepSequence(list(generator(p, d)))
            if color is not None:
                seq.final.color = color
            return seq

        return build

    return decorate


def axis_cylinder(radius: float, height: float):
    """A cylinder along +Z with its base at the origin and its axis on it."""
    return Cylinder(radius, height, align=CCM)
