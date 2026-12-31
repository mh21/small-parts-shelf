"""Builder-mode twin of model.py — the same shelf parts, built with
build123d's context-manager API.

model.py builds every part as expressions on shape values: a slab, then
``board -= cut`` per feature, placements composed as ``Pos * Rot``
locations. This module builds the identical geometry the builder way:
``with BuildPart()`` holds the workpiece, features enter sequentially —
located primitives with ``mode=Mode.SUBTRACT``, profile sketches cut
through by ``extrude(..., mode=Mode.SUBTRACT)`` — and the ``Locations``
context instantiates one feature per location, so the eight slits are a
single statement. The parameter block, the derived-value chain, and the
sanity guards are shared: everything numeric imports from model, so the
two modules can differ in construction style, never in numbers.

Frame conventions and boolean overshoots match model.py exactly;
test_model_builder.py proves geometric identity part by part (volumes,
bounding boxes, centers of mass against the algebraic results).

Builder-mode findings this twin records:

- The Locations context carries the repetition: one Rectangle drawn at
  eight locations cuts all eight slits in one boolean; the algebraic
  mode writes the same as a comprehension of eight positioned boxes.
- BuildPart fuses touching solids on add, so the keyhole plate needs
  its own builder — built in the board's BuildPart it would weld onto
  the rebate floor — while the plate's own two stamped layers fuse in
  one builder exactly as the stamped construction joins them.
- Plane.XZ's normal is -Y: profile cuts entering from the back face
  sit at ``Plane.XZ.offset(1)`` (a plane 1 mm behind the board) and
  extrude against the normal with negative amounts. The sign chain is
  invisible in the code; the algebraic mode states the cut's extent
  in one expression.
- There is no cut() function: subtraction is ``mode=Mode.SUBTRACT`` on
  whatever operation carries it.
"""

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
    Locations,
    Mode,
    Plane,
    Pos,
    Rectangle,
    Rot,
    Shape,
    extrude,
    fillet,
)

from model import Derived, Params, _leaves, _placed

MM = Align.MIN  # corner anchoring, matching OpenSCAD's cube()
CCM = (Align.CENTER, Align.CENTER, Align.MIN)  # axis cylinders: base on the plane, axis on the point


def side_board(p: Params, d: Derived, with_plate: bool | None = None) -> Compound:
    """One side board — routed on the inner face; one drawing serves both
    sides, the second board is simply flipped in use.

    Built as the fabrication runs: slab first, then the back notch, the
    slit pattern, the joinery holes, and (wall-mounted) the rebate with
    its pilot holes, each feature located and subtracted in turn. The
    board and its keyhole plate return as separate solids of one
    Compound, colored like the OpenSCAD preview: Peru wood, Silver
    plate.
    """
    with BuildPart() as board:
        # The slab.
        Box(p.wood, d.depth, d.side_h, align=(MM, MM, MM))

        # Back notch: notch_depth deep, notch_width wide, cut into the
        # inner face at the back edge, running edge to edge the full
        # board height — no stop block. Profile in the thickness-height
        # plane, extruded forward over the notch's width.
        with BuildSketch(Plane.XZ.offset(1)) as s:
            with Locations((-1, -1)):
                Rectangle(p.notch_depth + 1, d.side_h + 2, align=(MM, MM))
        extrude(amount=-(d.notch_width + 1), mode=Mode.SUBTRACT)

        # Slits: one per row, running the full depth from the front edge
        # into the back notch — the same routed profile at every level.
        with BuildSketch(Plane.XZ.offset(1)) as s:
            with Locations([(-1, d.cheek_1 + k * d.pitch) for k in range(p.rows)]):
                Rectangle(p.slit_depth + 1, d.slit_h, align=(MM, MM))
        extrude(amount=-(d.depth + 2), mode=Mode.SUBTRACT)

        # Joinery documentation, once per corner zone: two dowel holes
        # and two screw through-holes, drilled from the inner face.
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

        if p.wall_mount:
            # The rebate: the band's rear face routed plate_emboss deep
            # across the full stock width, from its stop block (the
            # design's only one) to the top edge (open there).
            with BuildSketch(Plane.XZ.offset(1)) as s:
                with Locations((-1, d.rebate_bottom)):
                    Rectangle(p.wood + 2, d.side_h - d.rebate_bottom + 1, align=(MM, MM))
            extrude(amount=-(p.plate_emboss + 1), mode=Mode.SUBTRACT)

            # Pilot holes for the plate's fastening screws, drilled
            # through the rebate floor into the band.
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

    plate = None
    if p.wall_mount and (with_plate is None or with_plate):
        plate = hanger_plate(p, d)

    board.part.color = Color("Peru")
    children = [board.part]
    if plate is not None:
        plate.color = Color("Silver")
        children.append(plate)
    return Compound(children=children)


def hanger_plate(p: Params, d: Derived) -> Shape:
    """The keyhole hanger plate, drawn in its installed position recessed
    in the rebate: the base rides on the rebate floor, the crown's back
    face lands flush on the wood's back plane, centered on the top slit.

    Stamped construction, two layers fused as drawn: the base sketch
    (stadium outline minus the big channel) extrudes plate_t thick along
    the rebate floor, the crown sketch (rounded pad minus the keyhole
    opening) extrudes the emboss height behind it, and the screw bores
    with their countersink dishes subtract from the flat base outside
    the crown's footprint (asserted in model.check).
    """
    r_cap = p.plate_w / 2
    cap_lo = d.plate_bottom + r_cap
    cap_hi = d.plate_bottom + p.plate_len - r_cap
    slot_end = d.keyhole_z + d.keyhole_drop - p.keyhole_slot_w / 2

    with BuildPart() as plate:
        # Base layer: the stadium outline with the channel stamped out,
        # plate_t thick against the rebate floor.
        with BuildSketch(Plane.XZ.offset(-p.plate_emboss)) as s:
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

        # Crown layer: the embossed pad — a rounded rectangle over the
        # keyhole's span, full plate width — minus the keyhole opening,
        # extruded to the emboss height behind the base.
        with BuildSketch(Plane.XZ.offset(-(p.plate_emboss - p.plate_t))) as s:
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

        # Plate fastening screws, symmetric about the plate's midpoint:
        # the ø3.8 bores through the flat base, the measured ø5
        # countersink dishes stamped into the base's back face (the wall
        # side; cone angle 90°).
        for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2):
            z = d.plate_bottom + p.plate_len / 2 + dz
            with Locations(
                Pos(p.wood / 2, p.plate_emboss - p.plate_t - 1, z) * Rot(-90, 0, 0)
            ):
                Cylinder(p.plate_screw_d / 2, p.plate_t + 2, align=CCM, mode=Mode.SUBTRACT)
            with Locations(Pos(p.wood / 2, p.plate_emboss - p.plate_t, z) * Rot(-90, 0, 0)):
                Cone(
                    p.csk_d / 2,
                    p.plate_screw_d / 2,
                    (p.csk_d - p.plate_screw_d) / 2,
                    align=CCM,
                    mode=Mode.SUBTRACT,
                )
    return plate.part


def deck_board(p: Params, d: Derived, is_top: bool) -> Shape:
    """Bottom or top board: spans between the side boards, purely
    structural. The back notch is cut into the inner face — the bottom
    board's top face, the top board's bottom face."""
    with BuildPart() as board:
        Box(d.inner_w, d.depth, p.wood, align=(MM, MM, MM))

        # Back notch, full width, on the inner face.
        z = -1 if is_top else p.wood - p.notch_depth
        with Locations((-1, -1, z)):
            Box(
                d.inner_w + 2,
                d.notch_width + 1,
                p.notch_depth + 1,
                align=(MM, MM, MM),
                mode=Mode.SUBTRACT,
            )

        # Dowel holes and screw pilots in each end face, matching the
        # side boards' corner zones.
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
    board.part.color = Color("Peru")
    return board.part


def back_pane(p: Params, d: Derived) -> Shape:
    """The back pane: a pane_t slab with the two upper step corners cut
    off, modeled flat in its own frame (X width, Y height from the bottom
    edge, Z thickness; the Z = pane_t face is the front)."""
    lower_w = d.inner_w + 2 * (p.notch_depth - p.pane_side_clear)
    total_h = d.pane_top - d.pane_bottom
    step_y = d.pane_step - d.pane_bottom
    with BuildPart() as pane:
        Box(lower_w, total_h, p.pane_t, align=(MM, MM, MM))
        with Locations([(-1, step_y, -1), (lower_w - p.notch_depth, step_y, -1)]):
            Box(
                p.notch_depth + 1,
                total_h - step_y + 1,
                p.pane_t + 2,
                align=(MM, MM, MM),
                mode=Mode.SUBTRACT,
            )
    pane.part.color = Color("BurlyWood")
    return pane.part


def box_placeholder(p: Params, d: Derived) -> Shape:
    """The organizer box's stepped cross-section — the lower section
    (height lower_h) narrower than the lid section by step per side; lid
    up."""
    with BuildPart() as box:
        with Locations((0, 0, d.lower_h)):
            Box(p.box.x, p.box.y, p.box.z - d.lower_h, align=(MM, MM, MM))
        with Locations((p.step, 0, 0)):
            Box(p.box.x - 2 * p.step, p.box.y, d.lower_h, align=(MM, MM, MM))
    box.part.color = Color("SteelBlue")
    return box.part


# --- views (the placements are the mode-neutral Location algebra of model.py) ---


def assembly_parts(p: Params, d: Derived) -> list[tuple[str, Shape]]:
    """The carcass assembled in its own frame — X across the width (the
    sides' inner faces at 0 and inner_w), Y depth with the back at 0, Z
    height — with the boxes, pane and hanger plates in position. The
    exploded toggle spreads the parts along their assembly paths: side
    boards outward, top board up, bottom board down, boxes forward, the
    pane back along its entry axis. Returns the named, placed parts."""
    dd = 150 if p.exploded else 0
    parts = []

    parts.append(
        ("side-left", _placed(Pos(-dd, 0, 0), side_board(p, d).mirror(Plane.YZ)))
    )
    parts.append(
        ("side-right", _placed(Pos(d.inner_w + dd, 0, 0), side_board(p, d)))
    )
    parts.append(("bottom", _placed(Pos(0, 0, -dd), deck_board(p, d, is_top=False))))
    parts.append(
        ("top", _placed(Pos(0, 0, d.side_h - p.wood + dd), deck_board(p, d, is_top=True)))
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
                    back_pane(p, d),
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
                    box_placeholder(p, d),
                ),
            )
        )
    return parts


def assembly_view(p: Params, d: Derived) -> Compound:
    """The "assembly" view as one renderable compound."""
    return Compound(
        children=[s for _, s in assembly_parts(p, d) for s in _leaves(s)]
    )
