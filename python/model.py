"""Python + build123d port of shelf.scad — the small-parts shelf model.

The boxes (Sortimentskasten style) have a stepped cross-section: the lower
section is narrower than the lid section. They lie flat, lid up, and hang in
slits routed directly into the side boards' inner faces: the compartment
opening sits between the two section widths, each slit houses the wide lid
section (its shoulder rides the slit's bottom cheek, the rim overlapping the
groove), the narrow base hangs between the sides, and nothing sits below or
between boxes. A pane_t pane closes the rear, stops the boxes and stiffens
the carcass: its wide section rides the continuous rear void — one groove
running edge to edge, deepened to the full stock width by the rebate above
its start line — stepping narrow just below the plates, and enters from
behind through the groove mouths.

The OpenSCAD original (shelf.scad in the repo root) is the reference
implementation; this port mirrors its parameter block (same names, same
caliper-instruction comments), its derived-value chain, its sanity guards,
its parts, and its echo. The guards are plain ``assert`` statements raising
AssertionError exactly like the .scad's ``assert()``; every one is
firing-verified by the tests at an isolating override.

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
coincident faces linger; the overshoots stay inside voids. Cylinders that
place a hole on an axis use align=(CENTER, CENTER, MIN) — plain MIN align
would shift the axis off its position by the radius.
"""

from dataclasses import dataclass, replace
from typing import NamedTuple

from build123d import (
    Align,
    Box,
    Circle,
    Color,
    Compound,
    Cone,
    Cylinder,
    Location,
    Plane,
    Pos,
    Rectangle,
    Rot,
    Shape,
    extrude,
    offset,
)

MM = Align.MIN  # corner anchoring, matching OpenSCAD's cube()


class BoxDims(NamedTuple):
    """The reference box's outer dimensions: x width, y depth, z height."""

    x: float
    y: float
    z: float


# --- parameter block (same names and meanings as shelf.scad) ---


@dataclass(frozen=True)
class Params:
    # Box — replace with measured values before cutting
    box: BoxDims = BoxDims(399, 303, 50)  # caliper: outer dims including lid and latch overhang (measured): width (across shelf) x depth x height
    lid_h: float = 22  # caliper: the top/lid section's thickness (measured)
    step: float = 8  # caliper: the base section's width reduction per side (measured)

    # Layout — single column by construction: a second column would need a
    # partition board carrying grooves on both faces, and twice the groove
    # depth exceeds the stock thickness, leaving nothing.
    rows: int = 8  # shelf levels; the tower scales vertically
    notch_depth: float = 9  # back-notch depth into the board thickness; sized at 9 to match the plate's centered line — one offset number on the back view; the pane's nailing land is this wide
    slit_depth: float = 9  # groove depth into the board thickness; equals notch_depth by default — one plunge setting for every groove
    merge_margin: float = 2  # the rebate's start line clears the neighboring slit lines by this
    rebate_clear: float = 2  # the rebate starts this far below the plate's bottom edge

    # Material and tooling
    wood: float = 18  # caliper: side/bottom/top stock thickness — measured
    pane_t: float = 3  # caliper: HDF pane thickness — measured
    bit_d: float = 16  # caliper: straight router bit diameter — measured; sets the slit two-pass offset

    # Clearances
    vert_clear: float = 7  # vertical gap above each box's lid, under the next box's hanging base
    front_recess: float = 4  # box front sits this far behind the carcass front
    base_side_clear: float = 1  # play between each box's hanging base and the side boards' inner faces, per side
    slit_top_clear: float = 1.5  # play above the lid section inside its slit
    pane_side_clear: float = 0.5  # pane side play, per side: lower edges stop short of the groove floors, upper section clears the sides
    pane_plate_clear: float = 2  # pane step clears the hanger plate's bottom edge by this, riding the continuous land up to it
    notch_width_clear: float = 0  # zero clearance by the user's call: the pane fills its groove exactly, back face flush with the wood's back plane — bump if the HDF binds on entry

    # Toggles
    wall_mount: bool = True  # keyhole-plate wall-mount documentation
    show_dowels: bool = True  # dowel-hole documentation
    show_screws: bool = True  # screw through-hole documentation
    show_labels: bool = True  # panel labels in the "all" net view
    exploded: bool = False  # "assembly" view: spread the parts along their assembly paths
    show_pane: bool = True  # "assembly" view: hide the pane to see the boxes through the carcass
    show_dims: bool = True  # shop-drawing views: dimension annotations

    # Shop-drawing style: pure line-work — every element keeps its own contour
    dim_line_w: float = 0.35  # dimension and extension line weight
    dim_arrow_l: float = 4  # arrowhead length
    dim_arrow_w: float = 1.2  # arrowhead width
    dim_text_gap: float = 1.5  # label clearance from the dimension line
    dim_text_size: float = 10  # label text height
    leader_ink_gap: float = 0.75  # a leader label's baseline rides this far above its shoulder
    draw_w_feature: float = 0.6  # feature line weight (cut edges)
    draw_w_outline: float = 1.0  # board outline line weight
    draw_gap: float = 0.3  # junction gap between drawn elements

    # Keyhole hanger plate — measured values
    plate_len: float = 45  # caliper: overall plate length as mounted (vertical) — measured
    plate_w: float = 16  # caliper: overall plate width — measured
    plate_t: float = 1  # caliper: the plate's base thickness — measured
    plate_emboss: float = 3  # caliper: total thickness at the embossed keyhole region — measured (a 2 mm raised pocket)
    keyhole_d: float = 9.5  # caliper: the round entry's widest diameter — measured
    keyhole_off: float = 19  # caliper: the round entry's center from the plate's lower end — measured (the keyhole sits off-center)
    keyhole_slot_w: float = 4.5  # caliper: the narrow slot's width — measured
    keyhole_total: float = 18  # caliper: the keyhole opening's full height, entry bottom to slot apex — measured
    plate_screw_d: float = 3.8  # caliper: fastening-screw hole diameter — measured
    csk_d: float = 5  # caliper: the screw holes' countersink mouth at the crown's back face — measured; the cone angle is assumed 90°
    plate_screw_pilot_d: float = 2.5  # pilot into the band behind each plate hole: the softwood rule at the mid-range shank of the 2.5-3.5 csk screws
    plate_pilot_depth: float = 12  # the pilot's depth into the band, measured from the rebate floor where the plate's base seats
    screw_web_margin: float = 2  # the plate screws' rims clear the top slit's cheek and ceiling by this
    plate_screw_spacing: float = 34  # caliper: the screw pair's spacing — ø3.8 holes symmetric about the plate's midpoint (confirmed), at 5.5 and 39.5 mm from the lower end; the keyhole center sits 3.5 mm below the pair's midpoint

    # Presentation
    net_gap: float = 25  # "all" net view: presentation gap between adjacent boards

    # Joinery hardware (documented hole sizes)
    dowel_d: float = 8  # fluted beech dowels 8 x 40
    dowel_cover: float = 4  # wood remaining over a side board's dowel hole
    dowel_depth_side: float = 14  # the side board's dowel half: its stock thickness bounds it (wood minus the cover)
    dowel_depth_deck: float = 26  # the deck board's dowel half: the rest of the 40 mm dowel — the board's length doesn't bound it
    screw_d: float = 4.5  # 4.5 x 60 countersunk screws, through the sides into the deck pilots
    screw_pilot_d: float = 3  # receiving-board pilot for the 4.5 screws: ~65% of the shank (the softwood rule)
    screw_pilot_depth: float = 35  # pilot depth into each deck-board end face

    # Joinery layout, fractions of the board depth
    dowel_yf: tuple = (0.30, 0.70)  # dowel holes per corner zone
    screw_yf: tuple = (0.15, 0.85)  # screw through-holes per corner zone


# --- derived values (the same chain shelf.scad computes) ---


@dataclass(frozen=True)
class Derived:
    base_w: float  # the box's narrow lower section
    lower_h: float  # the base section's height (box.z pending measurement)
    keyhole_drop: float  # slot apex above the entry center; derives from the measured total
    inner_w: float
    lid_overlap: float  # lid rims overlap the grooves
    slit_h: float  # slit houses the lid section
    notch_width: float  # back notch width: the pane fills it exactly, flush with the back plane
    pitch: float  # vertical level pitch
    base_hang_clear: float  # the tilt-entry clearance under every hanging base, uniform with the inter-box gap
    cheek_1: float  # first slit's cheek: clears the bottom board by the hanging base
    side_h: float  # the gap above the top box equals the inter-box clearance
    depth: float
    plate_x: float  # plate center: centered across the rear edge thickness
    plate_center: float  # the plate straddles the top slit, centered on it
    plate_bottom: float  # the plate's lower edge
    keyhole_z: float  # keyhole center height (the keyhole sits off-center)
    pad_mid: float  # the crown's footprint centers on the keyhole's span
    pad_half: float  # the crown's half-height: the keyhole square plus the corner offset
    rebate_bottom: float  # the rebate's stop-block line (the design's only stop block): below the plate, in the top web
    pane_bottom: float  # pane bottom edge: 1 mm above the bottom board's land
    pane_top: float  # pane top edge: 1.5 mm below the top board's land
    pane_step: float  # pane step: clears the plate's bottom edge, riding the continuous land up to it


def derive(p: Params) -> Derived:
    return Derived(
        base_w=p.box.x - 2 * p.step,
        lower_h=p.box.z - p.lid_h,
        keyhole_drop=p.keyhole_total - p.keyhole_d / 2,
        inner_w=p.box.x - 2 * p.step + 2 * p.base_side_clear,
        lid_overlap=(p.box.x - (p.box.x - 2 * p.step + 2 * p.base_side_clear)) / 2,
        slit_h=p.lid_h + p.slit_top_clear,
        notch_width=p.pane_t + p.notch_width_clear,
        pitch=p.box.z + p.vert_clear,
        base_hang_clear=p.vert_clear,
        cheek_1=p.wood + (p.box.z - p.lid_h) + p.vert_clear,
        side_h=p.wood
        + (p.wood + (p.box.z - p.lid_h) + p.vert_clear - p.wood)
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.box.z - (p.box.z - p.lid_h))
        + p.vert_clear
        + p.wood,
        depth=p.pane_t + p.notch_width_clear + p.box.y + p.front_recess,
        plate_x=p.wood / 2,
        plate_center=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.lid_h + p.slit_top_clear) / 2,
        plate_bottom=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.lid_h + p.slit_top_clear) / 2
        - p.plate_len / 2,
        keyhole_z=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.lid_h + p.slit_top_clear) / 2
        - p.plate_len / 2
        + p.keyhole_off,
        pad_mid=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.lid_h + p.slit_top_clear) / 2
        - p.plate_len / 2
        + p.keyhole_off
        + (p.keyhole_total - p.keyhole_d / 2 - p.keyhole_d / 2) / 2,
        pad_half=(p.keyhole_total - 2) / 2 + 4,
        rebate_bottom=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.lid_h + p.slit_top_clear) / 2
        - p.plate_len / 2
        - p.rebate_clear,
        pane_bottom=p.wood - p.notch_depth + 1,
        pane_top=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.box.z - (p.box.z - p.lid_h))
        + p.vert_clear
        + p.wood
        - p.wood
        + p.notch_depth
        - 1.5,
        pane_step=p.wood
        + (p.box.z - p.lid_h)
        + p.vert_clear
        + (p.rows - 1) * (p.box.z + p.vert_clear)
        + (p.lid_h + p.slit_top_clear) / 2
        - p.plate_len / 2
        - p.pane_plate_clear,
    )


def with_overrides(p: Params, **overrides) -> Params:
    """A copy of p with fields replaced — the -D override mechanism."""
    return replace(p, **overrides)


# --- sanity guards (the same block shelf.scad asserts, same order) ---


def check(p: Params, d: Derived) -> None:
    """Raise AssertionError on any violated guard, as the .scad model does.

    Running with python -O would strip these asserts away, like any assert
    statement; the guards are part of the model's contract with its builder,
    so run the model without -O.
    """
    assert d.base_w < d.inner_w < p.box.x, (
        f"inner_w ({d.inner_w}) must sit between the base width ({d.base_w})"
        " and the lid span"
    )
    assert d.slit_h < d.pitch, (
        f"slit_h ({d.slit_h}) must be below the level pitch ({d.pitch})"
    )
    assert p.slit_depth >= d.lid_overlap + 1.5, (
        f"slit_depth ({p.slit_depth}) must exceed the lid overlap"
        f" ({d.lid_overlap}) by at least 1.5 — the bearing strip under the"
        " shoulder; deepen the slit or narrow the opening (base_side_clear)"
    )
    assert p.slit_depth >= d.lid_overlap + p.base_side_clear, (
        f"slit_depth ({p.slit_depth}) must keep the grooves looser than the"
        f" base (lid overlap {d.lid_overlap} + base_side_clear"
        f" {p.base_side_clear}) — otherwise the grooves bind first and the"
        " tilt entry over-constrains; grow slit_depth or shrink"
        " base_side_clear"
    )
    # Back entry: the pane's edges pass every slit band, so each must be
    # void at least as deep as they reach.
    assert p.slit_depth >= p.notch_depth - p.pane_side_clear, (
        f"slit_depth ({p.slit_depth}) must stay at least the pane's edge"
        f" reach (notch_depth {p.notch_depth} - pane_side_clear"
        f" {p.pane_side_clear}) — the pane's back-entry slide passes every"
        " slit band and jams on any shallower one; raise slit_depth or"
        " reduce pane_side_clear"
    )
    assert p.slit_depth <= p.notch_depth, (
        f"slit_depth ({p.slit_depth}) must not exceed notch_depth"
        f" ({p.notch_depth}) — the slits merge into the back notch; equal"
        " depths give one plunge setting for every groove"
    )
    assert p.notch_depth >= 5, (
        f"notch_depth ({p.notch_depth}) must give the pane a nailing land"
        " at least 5 wide"
    )
    assert p.wood - p.notch_depth >= 5, (
        f"the rear rim ({p.wood - p.notch_depth} thick) must stay sound —"
        " shrink notch_depth or use thicker stock"
    )
    assert p.dowel_depth_side <= p.wood - p.dowel_cover, (
        f"the side board's dowel depth ({p.dowel_depth_side}) must leave"
        f" {p.dowel_cover} of the {p.wood} stock over the hole — deepen the"
        " deck half instead"
    )
    assert d.plate_bottom + p.plate_len <= d.side_h - 5, (
        f"the plate's top ({d.plate_bottom + p.plate_len}) must stay 5 mm"
        f" below the board top ({d.side_h}) — the plate centers on the top"
        " slit, so use a shorter plate"
    )
    assert p.plate_w <= p.wood, (
        f"plate_w ({p.plate_w}) must fit the full stock thickness"
        f" ({p.wood})"
    )
    assert (
        p.plate_w / 2 - (p.plate_screw_spacing / 2 - (p.plate_len - p.plate_w) / 2)
        >= p.plate_screw_d / 2 + 1
    ), (
        "the screw rims must stay inside the stadium outline with margin —"
        " the screws sit"
        f" {p.plate_screw_spacing / 2 - (p.plate_len - p.plate_w) / 2} mm"
        " into the end caps; narrow the spacing, widen the plate, or use a"
        " shorter plate"
    )
    assert p.plate_emboss >= d.notch_width, (
        f"the rebate ({p.plate_emboss} deep) must swallow the groove's full"
        f" width ({d.notch_width}) — the groove runs edge to edge and the"
        " rebate, cut from its stop line at the same depth setting,"
        " already removes the groove's strip above it, keeping the final"
        " solid identical; use a flatter plate or narrow the groove"
    )
    assert p.plate_emboss > p.plate_t, (
        f"the emboss ({p.plate_emboss}) must exceed the base thickness"
        f" ({p.plate_t}) — the crown is their difference"
    )
    assert p.wood - p.plate_emboss >= 15, (
        f"the rebate ({p.plate_emboss} deep) must leave 15 of the {p.wood}"
        " stock under its floor — use a flatter plate or thicker stock"
    )
    assert p.bit_d <= p.wood, (
        "the rebate's rail passes need the bit within the stock width:"
        f" bit_d ({p.bit_d}) must not exceed wood ({p.wood}) — the pass"
        " table's shaving pass would go negative"
    )
    assert p.screw_pilot_d <= p.screw_d, (
        f"the receiving-board pilot ({p.screw_pilot_d}) must not exceed the"
        f" screw shank ({p.screw_d}) — a pilot is smaller than its screw;"
        " see the softwood rule"
    )
    assert 2 * p.screw_pilot_depth < d.inner_w, (
        f"the end-face pilots ({p.screw_pilot_depth} deep each) must stay"
        f" apart in a {d.inner_w}-long board"
    )
    assert p.plate_screw_pilot_d <= p.plate_screw_d, (
        f"the band pilot ({p.plate_screw_pilot_d}) must not exceed the"
        f" plate's screw hole ({p.plate_screw_d}) — a pilot is smaller than"
        " its screw"
    )
    assert p.csk_d > p.plate_screw_d, (
        f"the countersink mouth ({p.csk_d}) must exceed the bore"
        f" ({p.plate_screw_d})"
    )
    assert (p.csk_d - p.plate_screw_d) / 2 <= p.plate_t, (
        f"the countersink dish ({(p.csk_d - p.plate_screw_d) / 2} deep) must"
        f" bottom inside the flat base ({p.plate_t} thick) — shrink the"
        " dish or thicken the base"
    )
    assert (
        d.plate_bottom + p.plate_len / 2 + p.plate_screw_spacing / 2 - p.csk_d / 2
        >= d.pad_mid + d.pad_half + 1
    ), (
        "the upper dish must sit clear of the crown: its near edge ("
        f"{d.plate_bottom + p.plate_len / 2 + p.plate_screw_spacing / 2 - p.csk_d / 2}"
        f") must top the pad's reach ({d.pad_mid + d.pad_half}) plus 1 —"
        " shrink the crown or narrow the spacing"
    )
    assert (
        d.pad_mid - d.pad_half - 1
        >= d.plate_bottom + p.plate_len / 2 - p.plate_screw_spacing / 2 + p.csk_d / 2
    ), (
        "the lower dish must sit clear of the crown: the pad's reach ("
        f"{d.pad_mid - d.pad_half}) plus 1 must clear the dish's near edge ("
        f"{d.plate_bottom + p.plate_len / 2 - p.plate_screw_spacing / 2 + p.csk_d / 2}"
        ") — shrink the crown or narrow the spacing"
    )
    assert (
        d.plate_bottom + 1 <= d.pad_mid - d.pad_half
        and d.pad_mid + d.pad_half <= d.plate_bottom + p.plate_len - 1
    ), (
        "the crown must fit inside the plate: its footprint ("
        f"{d.pad_mid - d.pad_half}..{d.pad_mid + d.pad_half}) must stay"
        " within the plate's span — grow the plate or shrink the crown"
    )
    assert (
        p.plate_screw_spacing / 2 - p.plate_screw_d / 2 - p.screw_web_margin
        >= d.slit_h / 2
    ), (
        "the plate screws must straddle the top slit with"
        f" {p.screw_web_margin} of rim clearance in the webs: spacing/2 ("
        f"{p.plate_screw_spacing / 2}) minus the rim ({p.plate_screw_d / 2})"
        f" and the margin must reach slit_h/2 ({d.slit_h / 2}) — narrow the"
        " spacing or the slit"
    )
    assert d.plate_bottom >= d.rebate_bottom, (
        f"the plate's bottom edge ({d.plate_bottom}) must sit at or above"
        f" the rebate's start ({d.rebate_bottom}) so the whole plate rides"
        " the rebate — restore the start-line derivation (rebate_bottom ="
        " plate_bottom - rebate_clear)"
    )
    assert d.rebate_bottom >= (
        d.cheek_1 + (p.rows - 2) * d.pitch + d.slit_h + p.merge_margin
    ), (
        f"the rebate's start ({d.rebate_bottom}) must clear the second-top"
        " slit's ceiling ("
        f"{d.cheek_1 + (p.rows - 2) * d.pitch + d.slit_h}) plus"
        f" {p.merge_margin} so the stop-block line sits in solid web — use"
        " a shorter plate"
    )
    assert d.rebate_bottom + p.merge_margin <= d.cheek_1 + (p.rows - 1) * d.pitch, (
        f"the rebate's start ({d.rebate_bottom}) must sit below the top"
        f" slit's cheek ({d.cheek_1 + (p.rows - 1) * d.pitch}) minus"
        f" {p.merge_margin} so the top slit merges into the rebate — use a"
        " shorter plate"
    )
    assert d.pane_top > d.pane_step > d.pane_bottom, (
        f"pane heights out of order: bottom {d.pane_bottom}, step"
        f" {d.pane_step}, top {d.pane_top}"
    )


def checked(p: Params) -> tuple[Params, Derived]:
    """derive + check: the model's entry point for building parts."""
    d = derive(p)
    check(p, d)
    return p, d


# --- parts (slab minus features, matching the fabrication story) ---


def _axis_cylinder(radius: float, height: float):
    """A cylinder along +Z with its base at the origin and its axis on it."""
    return Cylinder(radius, height, align=(Align.CENTER, Align.CENTER, Align.MIN))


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


def side_board(p: Params, d: Derived, with_plate: bool | None = None) -> Compound:
    """One side board — routed on the inner face; one drawing serves both
    sides, the second board is simply flipped in use.

    Returns the routed board plus (installed) the keyhole plate, colored
    like the OpenSCAD preview: Peru wood, Silver plate.
    """
    board = Box(p.wood, d.depth, d.side_h, align=(MM, MM, MM))

    # Back notch: notch_depth deep, notch_width wide, cut into the inner
    # face at the back edge, running edge to edge the full board height —
    # one rail-offset pass with no stop block. The rebate, routed from
    # its stop line at the same depth setting and at least the groove's
    # width (asserted), already removes the groove's strip above that
    # line, so the full-height cut changes nothing: identical final solid.
    board -= notch_cut(p, d)

    # Slits: one per row, running the full depth from the front edge into
    # the back notch.
    for cut in slit_cuts(p, d):
        board -= cut

    # Joinery documentation, once per corner zone: two dowel holes and two
    # screw through-holes.
    if p.show_dowels:
        for zy in (p.wood / 2, d.side_h - p.wood / 2):
            for yf in p.dowel_yf:
                board -= (
                    Pos(-1, yf * d.depth, zy)
                    * Rot(0, 90, 0)
                    * _axis_cylinder(p.dowel_d / 2, p.dowel_depth_side + 1)
                )
    if p.show_screws:
        for zy in (p.wood / 2, d.side_h - p.wood / 2):
            for yf in p.screw_yf:
                board -= (
                    Pos(-1, yf * d.depth, zy)
                    * Rot(0, 90, 0)
                    * _axis_cylinder(p.screw_d / 2, p.wood + 2)
                )

    plate = None
    if p.wall_mount:
        # The rebate: the band's rear face routed plate_emboss deep across
        # the full stock width, from its stop block (the design's only
        # one) to the top edge (open there).
        board -= rebate_cut(p, d)

        # Pilot holes for the plate's fastening screws, drilled through the
        # rebate floor into the band.
        for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2):
            board -= (
                Pos(p.wood / 2, -1, d.plate_bottom + p.plate_len / 2 + dz)
                * Rot(-90, 0, 0)
                * _axis_cylinder(
                    p.plate_screw_pilot_d / 2,
                    p.plate_emboss + p.plate_pilot_depth + 1,
                )
            )

        if with_plate is None or with_plate:
            plate = hanger_plate(p, d)

    board.color = Color("Peru")
    children = [board]
    if plate is not None:
        plate.color = Color("Silver")
        children.append(plate)
    return Compound(children=children)


def _stadium_2d(p: Params, d: Derived):
    """The plate's stadium outline in the (thickness, height) sketch frame:
    both ends semicircular, radius plate_w/2, overall plate_len."""
    r_cap = p.plate_w / 2
    cap_lo = d.plate_bottom + r_cap
    cap_hi = d.plate_bottom + p.plate_len - r_cap
    return Pos(p.wood / 2, d.plate_bottom + p.plate_len / 2) * (
        Rectangle(p.plate_w, cap_hi - cap_lo)
        + Pos(0, (cap_hi - cap_lo) / 2) * Circle(r_cap)
        + Pos(0, -(cap_hi - cap_lo) / 2) * Circle(r_cap)
    )


def _channel_2d(p: Params, d: Derived):
    """The base's big channel: the hull of two keyhole_d circles, one at
    the entry's center, one at the slot-end circle's center — open at the
    full entry diameter all the way up to the slot-end center."""
    slot_end = d.keyhole_z + d.keyhole_drop - p.keyhole_slot_w / 2
    return Pos(p.wood / 2, d.keyhole_z + (slot_end - d.keyhole_z) / 2) * (
        Rectangle(p.keyhole_d, slot_end - d.keyhole_z)
        + Pos(0, (slot_end - d.keyhole_z) / 2) * Circle(p.keyhole_d / 2)
        + Pos(0, -(slot_end - d.keyhole_z) / 2) * Circle(p.keyhole_d / 2)
    )


def _pad_2d(p: Params, d: Derived):
    """The crown's embossed pad: a rounded rectangle covering the keyhole
    opening and the base's channel beneath it, full plate width, corner
    radius 4, centered on the keyhole's span."""
    return Pos(p.wood / 2, d.pad_mid) * offset(
        Rectangle(p.plate_w - 8, p.keyhole_total - 2), 4
    )


def keyhole_opening_2d(p: Params, d: Derived):
    """The keyhole opening: the measured entry circle unioned with the
    narrow slot rising to its rounded end, which cradles the shank."""
    slot_end = d.keyhole_z + d.keyhole_drop - p.keyhole_slot_w / 2
    return Pos(p.wood / 2, d.keyhole_z) * Circle(p.keyhole_d / 2) + Pos(
        p.wood / 2, d.keyhole_z + (slot_end - d.keyhole_z) / 2
    ) * (
        Rectangle(p.keyhole_slot_w, slot_end - d.keyhole_z)
        + Pos(0, (slot_end - d.keyhole_z) / 2) * Circle(p.keyhole_slot_w / 2)
        + Pos(0, -(slot_end - d.keyhole_z) / 2) * Circle(p.keyhole_slot_w / 2)
    )


def hanger_plate(p: Params, d: Derived) -> Shape:
    """The keyhole hanger plate, drawn in its installed position recessed
    in the rebate: the base rides on the rebate floor, the crown's back
    face lands flush on the wood's back plane, centered on the top slit.

    Stamped construction, two layers: the base layer (plate_t, against the
    rebate floor) is the stadium outline minus the big channel, so the
    wall screw's head rides up inside the pocket directly on the wood;
    the crown layer (plate_t to plate_emboss) is the embossed pad minus
    the keyhole opening. The screw bores and their countersink dishes sit
    in the flat base outside the crown's footprint (asserted).
    """
    base_2d = _stadium_2d(p, d) - _channel_2d(p, d)
    base = Pos(0, p.plate_emboss, 0) * Rot(90, 0, 0) * extrude(base_2d, p.plate_t)

    crown_2d = _pad_2d(p, d) - keyhole_opening_2d(p, d)
    crown = Pos(0, p.plate_emboss - p.plate_t, 0) * Rot(90, 0, 0) * extrude(
        crown_2d, p.plate_emboss - p.plate_t
    )

    plate = base + crown
    # plate fastening screws, symmetric about the plate's midpoint: the
    # ø3.8 bores through the flat base, the measured ø5 countersink dishes
    # stamped into the base's back face (the wall side; cone angle 90°).
    for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2):
        z = d.plate_bottom + p.plate_len / 2 + dz
        plate -= (
            Pos(p.wood / 2, p.plate_emboss - p.plate_t - 1, z)
            * Rot(-90, 0, 0)
            * _axis_cylinder(p.plate_screw_d / 2, p.plate_t + 2)
        )
        plate -= (
            Pos(p.wood / 2, p.plate_emboss - p.plate_t, z)
            * Rot(-90, 0, 0)
            * Cone(
                p.csk_d / 2,
                p.plate_screw_d / 2,
                (p.csk_d - p.plate_screw_d) / 2,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        )
    return plate


def deck_board(p: Params, d: Derived, is_top: bool) -> Shape:
    """Bottom or top board: spans between the side boards, purely
    structural. The back notch is cut into the inner face — the bottom
    board's top face, the top board's bottom face."""
    board = Box(d.inner_w, d.depth, p.wood, align=(MM, MM, MM))

    # Back notch, full width, on the inner face.
    z = -1 if is_top else p.wood - p.notch_depth
    board -= Pos(-1, -1, z) * Box(
        d.inner_w + 2, d.notch_width + 1, p.notch_depth + 1, align=(MM, MM, MM)
    )

    # Dowel holes and screw pilots in each end face, matching the side
    # boards' corner zones.
    if p.show_dowels:
        for yf in p.dowel_yf:
            yy = yf * d.depth
            board -= (
                Pos(-1, yy, p.wood / 2)
                * Rot(0, 90, 0)
                * _axis_cylinder(p.dowel_d / 2, p.dowel_depth_deck + 1)
            )
            board -= (
                Pos(d.inner_w + 1, yy, p.wood / 2)
                * Rot(0, -90, 0)
                * _axis_cylinder(p.dowel_d / 2, p.dowel_depth_deck + 1)
            )
    if p.show_screws:
        for yf in p.screw_yf:
            yy = yf * d.depth
            board -= (
                Pos(-1, yy, p.wood / 2)
                * Rot(0, 90, 0)
                * _axis_cylinder(p.screw_pilot_d / 2, p.screw_pilot_depth + 1)
            )
            board -= (
                Pos(d.inner_w + 1, yy, p.wood / 2)
                * Rot(0, -90, 0)
                * _axis_cylinder(p.screw_pilot_d / 2, p.screw_pilot_depth + 1)
            )
    board.color = Color("Peru")
    return board


def back_pane(p: Params, d: Derived) -> Shape:
    """The back pane: a pane_t slab with the two upper step corners cut
    off, modeled flat in its own frame (X width, Y height from the bottom
    edge, Z thickness; the Z = pane_t face is the front)."""
    lower_w = d.inner_w + 2 * (p.notch_depth - p.pane_side_clear)
    total_h = d.pane_top - d.pane_bottom
    step_y = d.pane_step - d.pane_bottom
    pane = Box(lower_w, total_h, p.pane_t, align=(MM, MM, MM))
    for x0 in (-1, lower_w - p.notch_depth):
        pane -= Pos(x0, step_y, -1) * Box(
            p.notch_depth + 1, total_h - step_y + 1, p.pane_t + 2,
            align=(MM, MM, MM),
        )
    pane.color = Color("BurlyWood")
    return pane


def box_placeholder(p: Params, d: Derived) -> Shape:
    """The organizer box's stepped cross-section — the lower section
    (height lower_h) narrower than the lid section by step per side; lid
    up."""
    box_ = (
        Pos(p.step, 0, 0)
        * Box(p.box.x - 2 * p.step, p.box.y, d.lower_h, align=(MM, MM, MM))
    ) + Pos(0, 0, d.lower_h) * Box(
        p.box.x, p.box.y, p.box.z - d.lower_h, align=(MM, MM, MM)
    )
    box_.color = Color("SteelBlue")
    return box_


# --- views (each a Compound placed in its frame) ---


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
    parts = []

    # left side panel: hinged at the bottom board's left end, fallen
    # outward past the gap, inner face up
    parts.append(
        (
            "side-left",
            _placed(
                Pos(-p.net_gap, 0, p.wood) * Rot(0, -90, 0),
                side_board(p, d).mirror(Plane.YZ),
            ),
        )
    )

    # bottom board
    parts.append(("bottom", _placed(Location(), deck_board(p, d, is_top=False))))

    # right side panel: hinged at the bottom board's right end
    right_x = d.inner_w + p.net_gap
    parts.append(
        ("side-right", _placed(Pos(right_x, 0, p.wood) * Rot(0, 90, 0), side_board(p, d)))
    )

    # top board: unfolded from the right side board's far edge, flipped
    # inner-face-up (the two deck pieces are identical)
    top_x = d.inner_w + d.side_h + 2 * p.net_gap
    parts.append(
        (
            "top",
            _placed(
                Pos(top_x + d.inner_w, 0, p.wood) * Rot(0, 180, 0),
                deck_board(p, d, is_top=True),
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
                back_pane(p, d).mirror(Plane.XZ),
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

# --- derived-value echo (the cut list, as the model echoes it) ---


def _g(v) -> str:
    """Shortest-form number, matching OpenSCAD's str()."""
    return f"{v:.6g}"


def echo(p: Params, d: Derived) -> list[str]:
    """The cut list and wall-mount positions — the same lines every
    OpenSCAD render echoes, minus the ECHO: prefix."""
    return [
        f"carcass: {_g(d.inner_w + 2 * p.wood)} wide x {_g(d.depth)} deep x"
        f" {_g(d.side_h)} high ({p.rows} rows)",
        f"slit: {_g(d.slit_h)} tall x {_g(p.slit_depth)} deep, {_g(d.pitch)}"
        f" mm pitch, first cheek at Z = {_g(d.cheek_1)}; lid overlap"
        f" {_g(d.lid_overlap)}, bearing strip {_g(p.slit_depth - d.lid_overlap)},"
        f" groove-bind margin"
        f" {_g(p.slit_depth - d.lid_overlap - p.base_side_clear)}, lateral"
        f" play {_g(min(p.base_side_clear, p.slit_depth - d.lid_overlap))}"
        f" (base {_g(p.base_side_clear)}, rims"
        f" {_g(p.slit_depth - d.lid_overlap)})",
        f"back notch: {_g(p.notch_depth)} deep x {_g(d.notch_width)} wide;"
        " side boards edge to edge, full height (the rebate starts at Z ="
        f" {_g(d.rebate_bottom)} and swallows the groove's strip above;"
        " the land runs continuous)",
        f"side boards: 2 x {_g(d.side_h)} x {_g(d.depth)} x {_g(p.wood)}",
        f"deck boards: 2 x {_g(d.inner_w)} x {_g(d.depth)} x {_g(p.wood)}",
        f"back pane: {_g(d.inner_w + 2 * (p.notch_depth - p.pane_side_clear))}"
        f" wide below the step, {_g(d.inner_w - 2 * p.pane_side_clear)} above,"
        f" step {_g(d.pane_step - d.pane_bottom)} from the bottom edge,"
        f" {_g(d.pane_top - d.pane_bottom)} tall, {_g(p.pane_t)} thick,"
        " seating flush with the back edge, insertion margin"
        f" {_g(p.slit_depth - (p.notch_depth - p.pane_side_clear))}",
        f"routing, side board (x2): back notch — 1 rail-offset pass removing"
        f" exactly {_g(d.notch_width)} wide by {_g(p.notch_depth)} deep,"
        " edge to edge (full height); slits —"
        f" {_g(2 * p.rows)} passes (2 per row, offset ~{_g(d.slit_h - p.bit_d)}),"
        f" each {_g(p.slit_depth)} deep, rail-guided, full depth; hanger-plate"
        f" rebate — 2 rail passes (the bit plus a {_g(p.wood - p.bit_d)}"
        f" shaving) across the full {_g(p.wood)} width, {_g(p.plate_emboss)}"
        f" plunge, from its stop block at Z = {_g(d.rebate_bottom)} to"
        " the top edge",
        "routing, bottom + top boards (identical pieces): back notch — 1"
        " rail-offset pass each, removing exactly"
        f" {_g(d.notch_width)} wide by {_g(p.notch_depth)}, edge to edge",
        "routing, pane: circular saw — rip to the wide lower width, crosscut"
        " to overall height (the precision edges); jigsaw — the two step"
        " corners, just outside the line (clearance only, no routing)",
        f"wall screws: x = +/-{_g(d.inner_w / 2 + d.plate_x)} from the"
        f" carcass centerline (spacing {_g(d.inner_w + 2 * d.plate_x)}),"
        f" keyhole centers z = {_g(d.keyhole_z)} above the bottom edge; hung,"
        f" the shelf settles {_g(d.keyhole_drop)} lower",
        f"plate install: mark keyhole centers z = {_g(d.keyhole_z)} on both"
        " rear bands, set the plates into the rebate, screw through their"
        " holes into the backing",
    ]


def main() -> None:
    """Print the echo, as every OpenSCAD render does."""
    p, d = checked(Params())
    for line in echo(p, d):
        print(line)


if __name__ == "__main__":
    main()
