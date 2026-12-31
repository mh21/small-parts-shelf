"""Step-yielding construction model — each part as a sequence of named
intermediate states, one generator per part.

model_builder.py builds each part's final state in one BuildPart
context; this module builds the same parts as generator functions that
yield ``(label, shape)`` at every construction step, in the order
BUILD.md walks the part at the bench. Each yield is a stable snapshot
(build123d replaces the builder's working part per operation, so a
previously yielded shape keeps its state); the last yield is the
complete part. The server tessellates each state to STL on demand; the
viewer's step browser scrubs through them.

Drive each generator to completion with one ``list()`` call and build
nothing in between: while a generator is suspended at a yield its
BuildPart context is still build123d's active builder, so an
interleaved shape operation lands inside the suspended part (measured:
a stray Box fused into a suspended board mid-construction). The server
consumes every generator immediately.

The step order follows BUILD.md, which routes the hanger rebate before
the slits (the rebate's stop block is the design's only one), while
model.py and model_builder.py cut in code order. Subtraction
commutes, so the final states are identical to model.py's parts —
test_model_steps.py proves it per part on volume, center of mass and
bounding box. The B-Rep topology can differ with cut order, so the
builder twin's face/edge-count parity does not carry over to this
module.

Each step model builds the physical part once, in its own frame: the
two side boards are one board design (the second board is flipped in
use), the two deck boards are one piece flipped in use (the step model
builds the bottom orientation, notch on the top face), the two plates
are one stamping, and the boxes are one molding.
"""

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Cone,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Pos,
    Rectangle,
    Rot,
    extrude,
    fillet,
)

from model import Derived, Params

MM = Align.MIN  # corner anchoring, matching OpenSCAD's cube()
CCM = (Align.CENTER, Align.CENTER, Align.MIN)  # axis cylinders: base on the plane, axis on the point


def side_board_steps(p: Params, d: Derived):
    """Yield (label, shape) per construction step of one side board,
    BUILD.md's side-board order: slab, notch, rebate, slits, joinery,
    plate pilots."""
    with BuildPart() as board:
        Box(p.wood, d.depth, d.side_h, align=(MM, MM, MM))
        yield ("raw slab", board.part)

        # Back notch: rail-offset pass along the back edge, edge to edge
        # the full board height — no stop block.
        with BuildSketch(Plane.XZ.offset(1)):
            with Locations((-1, -1)):
                Rectangle(p.notch_depth + 1, d.side_h + 2, align=(MM, MM))
        extrude(amount=-(d.notch_width + 1), mode=Mode.SUBTRACT)
        yield ("back notch routed", board.part)

        if p.wall_mount:
            # Hanger-plate rebate: rail passes across the full stock
            # width, from its stop block (the design's only one) to the
            # top edge (open there).
            with BuildSketch(Plane.XZ.offset(1)):
                with Locations((-1, d.rebate_bottom)):
                    Rectangle(p.wood + 2, d.side_h - d.rebate_bottom + 1, align=(MM, MM))
            extrude(amount=-(p.plate_emboss + 1), mode=Mode.SUBTRACT)
            yield ("hanger rebate routed", board.part)

        # Slits: two stacked passes per row, full depth from the front
        # edge into the back notch, marked from the first cheek at the
        # pitch — one step per row.
        for k in range(p.rows):
            with BuildSketch(Plane.XZ.offset(1)):
                with Locations((-1, d.cheek_1 + k * d.pitch)):
                    Rectangle(p.slit_depth + 1, d.slit_h, align=(MM, MM))
            extrude(amount=-(d.depth + 2), mode=Mode.SUBTRACT)
            yield (f"slit {k + 1} routed", board.part)

        # Joinery at the corner bands: dowel holes and screw
        # through-holes drilled from the inner face.
        if p.show_dowels or p.show_screws:
            if p.show_dowels:
                with Locations(
                    [
                        Pos(-1, yf * d.depth, zy) * Rot(0, 90, 0)
                        for zy in (p.wood / 2, d.side_h - p.wood / 2)
                        for yf in p.dowel_yf
                    ]
                ):
                    Cylinder(
                        p.dowel_d / 2, p.dowel_depth_side + 1, align=CCM, mode=Mode.SUBTRACT
                    )
            if p.show_screws:
                with Locations(
                    [
                        Pos(-1, yf * d.depth, zy) * Rot(0, 90, 0)
                        for zy in (p.wood / 2, d.side_h - p.wood / 2)
                        for yf in p.screw_yf
                    ]
                ):
                    Cylinder(p.screw_d / 2, p.wood + 2, align=CCM, mode=Mode.SUBTRACT)
            yield ("joinery drilled", board.part)

        if p.wall_mount:
            # Pilots for the plate's fastening screws, drilled through
            # the rebate floor into the band.
            with Locations(
                [
                    Pos(p.wood / 2, -1, d.plate_bottom + p.plate_len / 2 + dz)
                    * Rot(-90, 0, 0)
                    for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2)
                ]
            ):
                Cylinder(
                    p.plate_screw_pilot_d / 2,
                    p.plate_emboss + p.plate_pilot_depth + 1,
                    align=CCM,
                    mode=Mode.SUBTRACT,
                )
            yield ("plate pilots drilled", board.part)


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


# The step models keyed by name. The server builds each once per
# (re)load; each yields the named states one part's construction runs
# through, the last the complete part.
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
