"""The construction model: every part authored as a builder-mode step
generator behind the @part_steps gateway.

model.py holds the mode-neutral contract — the parameter block, the
derived-value chain, the sanity guards, the cut-list echo — and this
module is the ONE construction: each part is a generator function with
one BuildPart context and one yield per construction step, in the order
BUILD.md walks the part at the bench. The finished part is the last
yield; the viewer's step browser scrubs the states.

The gateway exists because a generator suspended at a yield inside its
BuildPart leaves that context build123d's active builder, so any
interleaved shape operation lands inside the suspended part (measured:
a stray Box fused into a suspended board mid-construction). @part_steps
drives each generator with a single list() — the only drive anywhere —
asserts the build-scope stack unwound to the caller's depth afterward,
and returns an immutable StepSequence: .labels, .shapes, .final (the
last yield — the finished part), len(), and iteration over
(label, shape). The public type is not a generator, so no consumer can
ever hold a suspended context; the meta-test in test_model_steps.py
rejects any part constructor that escapes the gateway.

Authoring rules:

- The cut solids (slit_cuts, notch_cut, rebate_cut, joinery_cuts,
  plate_pilot_cuts) are named module-level values shared with the
  firing tests, and the generators resolve them from this module's
  namespace at call time — so the suite's monkeypatch mechanism (the
  full-height-notch identity test) keeps working. They are constructed
  BEFORE the BuildPart context opens and applied with insert(...,
  mode=Mode.SUBTRACT): a shape constructed inside a live builder scope
  publishes into the working part, so building a cut in place fuses its
  overshoot onto the board (measured: a mid-context Box left a phantom
  slab on the finished part).
- The deck, pane, plate, and box generators draw their features inline
  (sketch profiles, located primitives with explicit modes) — the
  builder-native authoring those parts' stories read best in.

The step order follows BUILD.md, which routes the hanger rebate before
the slits (the rebate's stop block is the design's only one).
Subtraction commutes, so the order is a bench-story choice; the
volume-exact tests pin the finished solids against closed-form analytic
values.

Each step model builds the physical part once, in its own frame: the
two side boards are one board design (the second board is flipped in
use), the two deck boards are one piece flipped in use (the step model
builds the bottom orientation, notch on the top face), the two plates
are one stamping, and the boxes are one molding.

Frame conventions (each part in its own frame, as in shelf.scad):

    side board   X: thickness, inner face at X = 0, +X outward through the
                 board; Y: depth, back edge at Y = 0, +Y toward the front;
                 Z: height, lower edge at Z = 0.
    deck boards  X: width; Y: depth, back edge at Y = 0; Z: thickness,
                 bottom-board orientation (top face = the inner face).
    pane         X: width; Y: height from the bottom edge; Z: thickness
                 (the Z = pane_t face is the front, toward the boxes).
    assembly     the carcass frame: X across the width (the sides' inner
                 faces at 0 and inner_w), Y depth with the back at 0,
                 Z height.

Boolean cuts overshoot the cut faces by ~1 mm (as in the .scad) so no
coincident faces linger; the overshoots stay inside voids. Cylinders
that place a hole on an axis use align=(CENTER, CENTER, MIN) — plain
MIN align would shift the axis off its position by the radius.
"""

import functools

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cone,
    Cylinder,
    Location,
    Locations,
    Mode,
    Plane,
    Pos,
    Rectangle,
    Rot,
    Shape,
    extrude,
    fillet,
    insert,
)
from build123d.build_common import _get_build_scope

from model import Derived, Params

MM = Align.MIN  # corner anchoring, matching OpenSCAD's cube()
CCM = (Align.CENTER, Align.CENTER, Align.MIN)  # axis cylinders: base on the plane, axis on the point


# --- the gateway: one drive, an unwound scope, an immutable result ---


class StepSequence:
    """One part's construction, fully materialized: the bench-step labels,
    the shape at each step, and the finished part. The public type of a
    part constructor — never a generator, so no consumer can hold a
    suspended build context. Immutable: the state is read-only."""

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
    """Decorate a part's step generator with the materializing gateway.

    The wrapped constructor drives its generator with one list() — the
    only drive anywhere, so the suspension windows inside the BuildPart
    context are never observable — asserts build123d's build-scope stack
    unwound to the caller's depth afterward, and returns the states as
    an immutable StepSequence. The part's material color lands on the
    final shape.
    """

    def decorate(generator):
        @functools.wraps(generator)
        def build(p: Params, d: Derived) -> StepSequence:
            before = _get_build_scope()
            steps = list(generator(p, d))
            # _get_build_scope is build123d-internal (0.15 exports no
            # public accessor); it reads the context stack every builder
            # pushes and pops, so a drive that leaked a scope fails here.
            assert _get_build_scope() is before, (
                f"{generator.__name__} left a build scope active — every "
                "builder context must exit before the generator returns"
            )
            seq = StepSequence(steps)
            if color is not None:
                seq.final.color = color
            return seq

        return build

    return decorate


def _axis_cylinder(radius: float, height: float):
    """A cylinder along +Z with its base at the origin and its axis on it."""
    return Cylinder(radius, height, align=CCM)


# --- the side board's cut solids (named values, shared with the tests) ---


def slit_cuts(p: Params, d: Derived) -> list[Shape]:
    """The per-row slit cut solids, in the side board's frame."""
    return [
        Pos(-1, -1, d.cheek_1 + k * d.pitch)
        * Box(p.slit_depth + 1, d.depth + 2, d.slit_h, align=(MM, MM, MM))
        for k in range(p.rows)
    ]


def notch_cut(p: Params, d: Derived) -> Shape:
    """The full-height back-notch cut solid (also used by the tests):
    edge to edge, no stop block."""
    return Pos(-1, -1, -1) * Box(
        p.notch_depth + 1, d.notch_width + 1, d.side_h + 2, align=(MM, MM, MM)
    )


def rebate_cut(p: Params, d: Derived) -> Shape:
    """The hanger-plate rebate cut solid: full stock width, open at the top."""
    return Pos(-1, -1, d.rebate_bottom) * Box(
        p.wood + 2, p.plate_emboss + 1, d.side_h - d.rebate_bottom + 1,
        align=(MM, MM, MM),
    )


def joinery_cuts(p: Params, d: Derived) -> list[Shape]:
    """The side board's joinery cuts, drilled from the inner face once per
    corner zone: dowel holes and screw through-holes, per the toggles."""
    cuts = []
    if p.show_dowels:
        cuts += [
            Pos(-1, yf * d.depth, zy) * Rot(0, 90, 0)
            * _axis_cylinder(p.dowel_d / 2, p.dowel_depth_side + 1)
            for zy in (p.wood / 2, d.side_h - p.wood / 2)
            for yf in p.dowel_yf
        ]
    if p.show_screws:
        cuts += [
            Pos(-1, yf * d.depth, zy) * Rot(0, 90, 0)
            * _axis_cylinder(p.screw_d / 2, p.wood + 2)
            for zy in (p.wood / 2, d.side_h - p.wood / 2)
            for yf in p.screw_yf
        ]
    return cuts


def plate_pilot_cuts(p: Params, d: Derived) -> list[Shape]:
    """The plate's fastening-screw pilots, drilled through the rebate floor
    into the band."""
    return [
        Pos(p.wood / 2, -1, d.plate_bottom + p.plate_len / 2 + dz) * Rot(-90, 0, 0)
        * _axis_cylinder(
            p.plate_screw_pilot_d / 2,
            p.plate_emboss + p.plate_pilot_depth + 1,
        )
        for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2)
    ]


def keyhole_opening_2d(p: Params, d: Derived):
    """The keyhole opening: the measured entry circle unioned with the
    narrow slot rising to its rounded end, which cradles the shank. The
    plate's crown sketch draws the same opening; the volume-exact test
    pins the two together through the analytic keyhole area."""
    slot_end = d.keyhole_z + d.keyhole_drop - p.keyhole_slot_w / 2
    return Pos(p.wood / 2, d.keyhole_z) * Circle(p.keyhole_d / 2) + Pos(
        p.wood / 2, d.keyhole_z + (slot_end - d.keyhole_z) / 2
    ) * (
        Rectangle(p.keyhole_slot_w, slot_end - d.keyhole_z)
        + Pos(0, (slot_end - d.keyhole_z) / 2) * Circle(p.keyhole_slot_w / 2)
        + Pos(0, -(slot_end - d.keyhole_z) / 2) * Circle(p.keyhole_slot_w / 2)
    )


# --- the parts: one generator per part, one yield per bench step ---


@part_steps(Color("Peru"))
def side_board_steps(p: Params, d: Derived):
    """Yield (label, shape) per construction step of one side board,
    BUILD.md's side-board order: slab, notch, rebate, slits, joinery,
    plate pilots."""
    # The cut solids are built before the context opens (see the module
    # docstring) and resolved from this module's namespace at call time.
    notch = notch_cut(p, d)
    rebate = rebate_cut(p, d) if p.wall_mount else None
    slits = slit_cuts(p, d)
    joinery = joinery_cuts(p, d)
    pilots = plate_pilot_cuts(p, d) if p.wall_mount else []

    with BuildPart() as board:
        Box(p.wood, d.depth, d.side_h, align=(MM, MM, MM))
        yield ("raw slab", board.part)

        # Back notch: rail-offset pass along the back edge, edge to edge
        # the full board height — no stop block.
        insert(notch, mode=Mode.SUBTRACT)
        yield ("back notch routed", board.part)

        if p.wall_mount:
            # Hanger-plate rebate: rail passes across the full stock
            # width, from its stop block (the design's only one) to the
            # top edge (open there).
            insert(rebate, mode=Mode.SUBTRACT)
            yield ("hanger rebate routed", board.part)

        # Slits: two stacked passes per row, full depth from the front
        # edge into the back notch, marked from the first cheek at the
        # pitch — one step per row.
        for k, cut in enumerate(slits):
            insert(cut, mode=Mode.SUBTRACT)
            yield (f"slit {k + 1} routed", board.part)

        # Joinery at the corner bands: dowel holes and screw
        # through-holes drilled from the inner face.
        if joinery:
            insert(joinery, mode=Mode.SUBTRACT)
            yield ("joinery drilled", board.part)

        if p.wall_mount:
            insert(pilots, mode=Mode.SUBTRACT)
            yield ("plate pilots drilled", board.part)


@part_steps(Color("Peru"))
def deck_board_steps(p: Params, d: Derived):
    """Yield (label, shape) per construction step of one deck board,
    built in the bottom orientation (notch on the top face); the top
    board is the same piece flipped in use."""
    with BuildPart() as board:
        Box(d.inner_w, d.depth, p.wood, align=(MM, MM, MM))
        yield ("raw slab", board.part)

        # Back notch: rail-offset pass, edge to edge, on the inner face.
        with Locations((-1, -1, p.wood - p.notch_depth)):
            Box(
                d.inner_w + 2,
                d.notch_width + 1,
                p.notch_depth + 1,
                align=(MM, MM, MM),
                mode=Mode.SUBTRACT,
            )
        yield ("back notch routed", board.part)

        # End faces: dowel holes and screw pilots at their depths,
        # matching the side boards' corner zones.
        if p.show_dowels or p.show_screws:
            if p.show_dowels:
                with Locations(
                    [Pos(-1, yf * d.depth, p.wood / 2) * Rot(0, 90, 0) for yf in p.dowel_yf]
                    + [
                        Pos(d.inner_w + 1, yf * d.depth, p.wood / 2) * Rot(0, -90, 0)
                        for yf in p.dowel_yf
                    ]
                ):
                    Cylinder(
                        p.dowel_d / 2, p.dowel_depth_deck + 1, align=CCM, mode=Mode.SUBTRACT
                    )
            if p.show_screws:
                with Locations(
                    [Pos(-1, yf * d.depth, p.wood / 2) * Rot(0, 90, 0) for yf in p.screw_yf]
                    + [
                        Pos(d.inner_w + 1, yf * d.depth, p.wood / 2) * Rot(0, -90, 0)
                        for yf in p.screw_yf
                    ]
                ):
                    Cylinder(
                        p.screw_pilot_d / 2,
                        p.screw_pilot_depth + 1,
                        align=CCM,
                        mode=Mode.SUBTRACT,
                    )
            yield ("end faces drilled", board.part)


@part_steps(Color("BurlyWood"))
def back_pane_steps(p: Params, d: Derived):
    """Yield (label, shape) per construction step of the back pane:
    the precision saw cuts, then the step-corner clearance cuts."""
    lower_w = d.inner_w + 2 * (p.notch_depth - p.pane_side_clear)
    total_h = d.pane_top - d.pane_bottom
    step_y = d.pane_step - d.pane_bottom
    with BuildPart() as pane:
        Box(lower_w, total_h, p.pane_t, align=(MM, MM, MM))
        yield ("sheet cut to size", pane.part)

        # The two upper step corners, jigsawed just outside the line —
        # clearance cuts only.
        with Locations([(-1, step_y, -1), (lower_w - p.notch_depth, step_y, -1)]):
            Box(
                p.notch_depth + 1,
                total_h - step_y + 1,
                p.pane_t + 2,
                align=(MM, MM, MM),
                mode=Mode.SUBTRACT,
            )
        yield ("step corners cut", pane.part)


@part_steps(Color("Silver"))
def hanger_plate_steps(p: Params, d: Derived):
    """Yield (label, shape) per construction step of the keyhole plate,
    its stamped construction: base, crown, bores, dishes — drawn in the
    side board's frame (its installed position in the rebate)."""
    r_cap = p.plate_w / 2
    cap_lo = d.plate_bottom + r_cap
    cap_hi = d.plate_bottom + p.plate_len - r_cap
    slot_end = d.keyhole_z + d.keyhole_drop - p.keyhole_slot_w / 2

    with BuildPart() as plate:
        # Base layer: the stadium outline with the big channel stamped
        # out, plate_t thick against the rebate floor.
        with BuildSketch(Plane.XZ.offset(-p.plate_emboss)):
            with Locations((p.wood / 2, d.plate_bottom + p.plate_len / 2)):
                Rectangle(p.plate_w, cap_hi - cap_lo)
                with Locations((0, (cap_hi - cap_lo) / 2), (0, -(cap_hi - cap_lo) / 2)):
                    Circle(r_cap)
            with Locations((p.wood / 2, d.keyhole_z + (slot_end - d.keyhole_z) / 2)):
                Rectangle(p.keyhole_d, slot_end - d.keyhole_z, mode=Mode.SUBTRACT)
                with Locations(
                    (0, (slot_end - d.keyhole_z) / 2), (0, -(slot_end - d.keyhole_z) / 2)
                ):
                    Circle(p.keyhole_d / 2, mode=Mode.SUBTRACT)
        extrude(amount=p.plate_t)
        yield ("base stamped", plate.part)

        # Crown layer: the embossed pad — a rounded rectangle over the
        # keyhole's span, full plate width — minus the keyhole opening.
        with BuildSketch(Plane.XZ.offset(-(p.plate_emboss - p.plate_t))):
            with Locations((p.wood / 2, d.pad_mid)):
                pad = Rectangle(p.plate_w, p.keyhole_total + 6)
                fillet(pad.vertices(), 4)
            with Locations((p.wood / 2, d.keyhole_z)):
                Circle(p.keyhole_d / 2, mode=Mode.SUBTRACT)
            with Locations((p.wood / 2, d.keyhole_z + (slot_end - d.keyhole_z) / 2)):
                Rectangle(p.keyhole_slot_w, slot_end - d.keyhole_z, mode=Mode.SUBTRACT)
                with Locations(
                    (0, (slot_end - d.keyhole_z) / 2), (0, -(slot_end - d.keyhole_z) / 2)
                ):
                    Circle(p.keyhole_slot_w / 2, mode=Mode.SUBTRACT)
        extrude(amount=p.plate_emboss - p.plate_t)
        yield ("crown embossed", plate.part)

        # Screw bores through the flat base, symmetric about the
        # plate's midpoint.
        for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2):
            z = d.plate_bottom + p.plate_len / 2 + dz
            with Locations(Pos(p.wood / 2, p.plate_emboss - p.plate_t - 1, z) * Rot(-90, 0, 0)):
                Cylinder(p.plate_screw_d / 2, p.plate_t + 2, align=CCM, mode=Mode.SUBTRACT)
        yield ("screw bores punched", plate.part)

        # The measured countersink dishes stamped into the base's back
        # face (the wall side; cone angle 90°).
        for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2):
            z = d.plate_bottom + p.plate_len / 2 + dz
            with Locations(Pos(p.wood / 2, p.plate_emboss - p.plate_t, z) * Rot(-90, 0, 0)):
                Cone(
                    p.csk_d / 2,
                    p.plate_screw_d / 2,
                    (p.csk_d - p.plate_screw_d) / 2,
                    align=CCM,
                    mode=Mode.SUBTRACT,
                )
        yield ("countersinks stamped", plate.part)


@part_steps(Color("SteelBlue"))
def box_steps(p: Params, d: Derived):
    """Yield (label, shape) per construction step of the organizer box
    placeholder: its two stepped sections, lid up."""
    with BuildPart() as box:
        with Locations((p.step, 0, 0)):
            Box(p.box.x - 2 * p.step, p.box.y, d.lower_h, align=(MM, MM, MM))
        yield ("lower section formed", box.part)

        with Locations((0, 0, d.lower_h)):
            Box(p.box.x, p.box.y, p.box.z - d.lower_h, align=(MM, MM, MM))
        yield ("lid section formed", box.part)


# The step models keyed by name. Each entry is a StepSequence per call;
# the last state is the complete part.
STEP_MODELS = {
    "side": side_board_steps,
    "deck": deck_board_steps,
    "pane": back_pane_steps,
    "plate": hanger_plate_steps,
    "box": box_steps,
}

# Which step model builds each viewer part: the physical parts are
# built once and flipped or duplicated in use.
_PART_STEP_MODEL = {
    "side-left": "side",
    "side-right": "side",
    "bottom": "deck",
    "top": "deck",
    "pane": "pane",
    "plate-left": "plate",
    "plate-right": "plate",
}


def step_model(part_name: str) -> str:
    """The step model key building part_name (boxes share one molding)."""
    if part_name.startswith("box-"):
        return "box"
    try:
        return _PART_STEP_MODEL[part_name]
    except KeyError:
        raise ValueError(f"no step model for part {part_name!r}") from None


def _finals(p: Params, d: Derived) -> dict:
    """Every part's finished solid, keyed by step-model name: each
    sequence driven once."""
    return {key: build(p, d).final for key, build in STEP_MODELS.items()}


# --- the finished parts and views (each a Compound placed in its frame) ---


def _leaves(shape: Shape, outer: Location | None = None) -> list[Shape]:
    """Flatten a shape hierarchy to its leaf solids with every ancestor
    location applied (Location * Compound keeps children in local
    coordinates, so the flatten has to compose the locations down; the
    located copies lose the .color attribute, so it travels along)."""
    if outer is None:
        outer = Location()
    if isinstance(shape, Compound) and shape.children:
        total = outer * shape.location
        out = []
        for child in shape.children:
            out.extend(_leaves(child, total))
        return out
    placed = shape.located(outer * shape.location)
    if shape.color is not None:
        placed.color = shape.color
    return [placed]


def _placed(loc: Location, shape: Shape) -> Compound:
    """shape at loc, flattened so every leaf solid carries its absolute
    location."""
    return Compound(children=_leaves(loc * shape))


def _side_compound(p: Params, f: dict) -> Compound:
    """The finished side board with its plate installed, as the assembly
    mounts it: the side and plate sequences' finals in one compound,
    Peru board and Silver plate."""
    children = [f["side"]]
    if p.wall_mount:
        children.append(f["plate"])
    return Compound(children=children)


def side_board(p: Params, d: Derived) -> Compound:
    """The finished side board with its plate installed: _side_compound
    over a fresh drive of the side and plate sequences."""
    return _side_compound(p, _finals(p, d))


def _deck_flip(p: Params, d: Derived) -> Location:
    """The flip that turns the deck final into the top board: the same
    piece rotated about its depth axis (the piece is symmetric end for
    end, so the flipped point set is the top-orientation board exactly)."""
    return Pos(d.inner_w, 0, p.wood) * Rot(0, 180, 0)


def deck_board(p: Params, d: Derived, is_top: bool = False) -> Shape:
    """The finished deck board: the deck sequence's final in the bottom
    orientation, or the same piece flipped into the top orientation
    (turned over in use)."""
    final = deck_board_steps(p, d).final
    if not is_top:
        return final
    flipped = final.located(_deck_flip(p, d))
    flipped.color = final.color  # located copies drop the attribute
    return flipped


def net_parts(p: Params, d: Derived) -> list[tuple[str, Shape]]:
    """The carcass unfolded paper-box-style into one flat layout — side,
    bottom, side, top in ring order plus the pane behind the bottom board,
    every routed face up. Returns the named, placed parts.

    The left side panel is the mirrored side board — the correct unfold of
    the left physical board. The .scad spells its placement as
    translate ∘ mirror ∘ rotate; mirror-then-rotate(-90 about Y) is the
    same map, and keeping the mirror a geometry op on the un-rotated
    board means the rotation can stay a plain Location.
    """
    f = _finals(p, d)
    side = _side_compound(p, f)
    parts = []

    # left side panel: hinged at the bottom board's left end, fallen
    # outward past the gap, inner face up
    parts.append(
        (
            "side-left",
            _placed(
                Pos(-p.net_gap, 0, p.wood) * Rot(0, -90, 0),
                side.mirror(Plane.YZ),
            ),
        )
    )

    # bottom board
    parts.append(("bottom", _placed(Location(), f["deck"])))

    # right side panel: hinged at the bottom board's right end
    right_x = d.inner_w + p.net_gap
    parts.append(
        ("side-right", _placed(Pos(right_x, 0, p.wood) * Rot(0, 90, 0), side))
    )

    # top board: unfolded from the right side board's far edge, flipped
    # inner-face-up (the two deck pieces are identical)
    top_x = d.inner_w + d.side_h + 2 * p.net_gap
    parts.append(
        (
            "top",
            _placed(
                Pos(top_x + d.inner_w, 0, p.wood) * Rot(0, 180, 0) * _deck_flip(p, d),
                f["deck"],
            ),
        )
    )

    # pane: hinged at its back edge across the gap, front face up, lifted
    # 1 mm off the plane
    pane_h = d.pane_top - d.pane_bottom
    parts.append(
        (
            "pane",
            _placed(
                Pos(p.pane_side_clear - p.notch_depth, -p.net_gap, 1),
                f["pane"].mirror(Plane.XZ),
            ),
        )
    )

    if p.show_labels:
        from build123d import Text, TextAlign

        def label(txt, x, y):
            t = extrude(
                Text(txt, 48, text_align=(TextAlign.CENTER, TextAlign.BOTTOM)),
                2,
            )
            t.color = Color("DimGray")
            return Pos(x, y, 0) * t

        parts.append(
            ("label", label("side", -p.net_gap - d.side_h / 2, d.depth + 15))
        )
        parts.append(("label", label("bottom", d.inner_w / 2, d.depth + 15)))
        parts.append(("label", label("side", right_x + d.side_h / 2, d.depth + 15)))
        parts.append(("label", label("top", top_x + d.inner_w / 2, d.depth + 15)))
        # the pane label sits south of the far edge
        parts.append(
            (
                "label",
                label("pane", d.inner_w / 2, -(p.net_gap + pane_h) - 10 - 48),
            )
        )
    return parts


def net_view(p: Params, d: Derived) -> Compound:
    """The "all" net view as one renderable compound."""
    return Compound(children=[s for _, s in net_parts(p, d) for s in _leaves(s)])


def assembly_parts(p: Params, d: Derived, finals: dict | None = None) -> list[tuple[str, Shape]]:
    """The carcass assembled in its own frame — X across the width (the
    sides' inner faces at 0 and inner_w), Y depth with the back at 0, Z
    height — with the boxes, pane and hanger plates in position. The
    exploded toggle spreads the parts along their assembly paths: side
    boards outward, top board up, bottom board down, boxes forward, the
    pane back along its entry axis. Returns the named, placed parts.

    finals overrides the part solids keyed by step-model name — the
    server passes its already-driven sequences' finals so a rebuild
    builds every part exactly once.
    """
    f = finals if finals is not None else _finals(p, d)
    dd = 150 if p.exploded else 0
    side = _side_compound(p, f)
    parts = []

    parts.append(
        ("side-left", _placed(Pos(-dd, 0, 0), side.mirror(Plane.YZ)))
    )
    parts.append(
        ("side-right", _placed(Pos(d.inner_w + dd, 0, 0), side))
    )
    parts.append(("bottom", _placed(Pos(0, 0, -dd), f["deck"])))
    parts.append(
        ("top", _placed(Pos(d.inner_w, 0, d.side_h + dd) * Rot(0, 180, 0), f["deck"]))
    )

    if p.show_pane:
        parts.append(
            (
                "pane",
                _placed(
                    Pos(
                        p.pane_side_clear - p.notch_depth,
                        d.notch_width - dd,
                        d.pane_bottom,
                    )
                    * Rot(90, 0, 0),
                    f["pane"],
                ),
            )
        )

    for k in range(p.rows):
        parts.append(
            (
                f"box-{k + 1}",
                _placed(
                    Pos(
                        (d.inner_w - p.box.x) / 2,
                        d.notch_width + dd,
                        d.cheek_1 + k * d.pitch - d.lower_h,
                    ),
                    f["box"],
                ),
            )
        )
    return parts


def assembly_view(p: Params, d: Derived) -> Compound:
    """The "assembly" view as one renderable compound."""
    return Compound(
        children=[s for _, s in assembly_parts(p, d) for s in _leaves(s)]
    )
