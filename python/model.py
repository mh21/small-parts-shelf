"""The model's mode-neutral contract: parameters, derived values, guards,
and the cut-list echo.

The boxes (Sortimentskasten style) have a stepped cross-section: the
lower section is narrower than the lid section. They lie flat, lid up,
and hang in slits routed directly into the side boards' inner faces:
the compartment opening sits between the two section widths, each slit
houses the wide lid section (its shoulder rides the slit's bottom
cheek, the rim overlapping the groove), the narrow base hangs between
the sides, and nothing sits below or between boxes. A pane_t pane
closes the rear, stops the boxes and stiffens the carcass: its wide
section rides the continuous rear void — one groove running edge to
edge, deepened to the full stock width by the rebate above its start
line — stepping narrow just below the plates, and enters from behind
through the groove mouths.

One construction exists — model_steps.py's builder-mode step generators
— so this module holds only the numbers it consumes: the parameter
block mirroring shelf.scad's (same names, same caliper-instruction
comments), the derived-value chain, the sanity guards, and the echo.
The OpenSCAD original (shelf.scad in the repo root) stays the reference
implementation; the echo-parity and drawing-label parity tests keep the
two in lockstep.

The guards are plain ``assert`` statements raising AssertionError
exactly like the .scad's ``assert()``; every one is firing-verified by
the tests at an isolating override. Running with python -O would strip
them away, like any assert statement; the guards are part of the
model's contract with its builder, so run the model without -O.
"""

from dataclasses import dataclass, replace
from typing import NamedTuple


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
        f" {p.merge_margin} so the top slit merges into the rebate — use"
        " a shorter plate"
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
