"""The model's design contract: parameters, derived values, guards, and
the cut list as data with its renderer.

The boxes (Sortimentskasten style) have a stepped cross-section: the
lower section is narrower than the lid section. They lie flat, lid up,
and hang in slits routed directly into the side boards' inner faces:
the compartment opening sits between the two section widths, each slit
houses the wide lid section (its shoulder rides the slit's bottom
cheek, the rim overlapping the groove), the narrow base hangs between
the sides, and nothing sits below or between boxes. An HDF pane closes
the rear, stops the boxes and stiffens the carcass: its wide
section rides the continuous rear void — one groove running edge to
edge, deepened to the full stock width by the rebate above its start
line — stepping narrow just below the plates, and enters from behind
through the groove mouths.

One construction exists — shelf.steps's step generators — so this
module holds only the numbers it consumes: the parameter block, the
derived-value chain, the sanity guards, and the cut list as data plus
its renderer. The contract
runners and the number formatter live in woodkit; shelf.scad in the
repo root is the historic OpenSCAD implementation the model was ported
from — kept as a reference, nothing runs it.

The guards are plain ``assert`` statements; every one is firing-verified
by the tests at an isolating override. Running with python -O would strip
them away, like any assert statement; the guards are part of the
model's contract with its builder, so run the model without -O.
"""

from dataclasses import dataclass
from typing import NamedTuple

from woodkit import contract
from woodkit.contract import with_overrides  # the design's override surface
from woodkit.numbers import fmt


class BoxDims(NamedTuple):
    """The reference box's outer dimensions: x width, y depth, z height."""

    x: float
    y: float
    z: float


# --- parameter block ---


@dataclass(frozen=True)
class Params:
    # Box — measured values; each parameter's comment names its caliper point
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


# --- derived values ---


@dataclass(frozen=True)
class Derived:
    base_w: float  # the box's narrow lower section
    lower_h: float  # the base section's height, derived as box.z - lid_h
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
    """The derived-value chain, bottom up: every value recomputes from
    the parameters through the named steps before it."""
    lower_h = p.box.z - p.lid_h
    slit_h = p.lid_h + p.slit_top_clear
    pitch = p.box.z + p.vert_clear
    keyhole_drop = p.keyhole_total - p.keyhole_d / 2
    cheek_1 = p.wood + lower_h + p.vert_clear
    # the plate straddles the top slit, centered on it
    top_slit_center = cheek_1 + (p.rows - 1) * pitch + slit_h / 2
    plate_bottom = top_slit_center - p.plate_len / 2
    keyhole_z = plate_bottom + p.keyhole_off
    side_h = cheek_1 + (p.rows - 1) * pitch + p.lid_h + p.vert_clear + p.wood
    return Derived(
        base_w=p.box.x - 2 * p.step,
        lower_h=lower_h,
        keyhole_drop=keyhole_drop,
        inner_w=p.box.x - 2 * p.step + 2 * p.base_side_clear,
        lid_overlap=(p.box.x - (p.box.x - 2 * p.step + 2 * p.base_side_clear)) / 2,
        slit_h=slit_h,
        notch_width=p.pane_t + p.notch_width_clear,
        pitch=pitch,
        base_hang_clear=p.vert_clear,
        cheek_1=cheek_1,
        side_h=side_h,
        depth=p.pane_t + p.notch_width_clear + p.box.y + p.front_recess,
        plate_x=p.wood / 2,
        plate_center=top_slit_center,
        plate_bottom=plate_bottom,
        keyhole_z=keyhole_z,
        pad_mid=keyhole_z + (keyhole_drop - p.keyhole_d / 2) / 2,
        pad_half=(p.keyhole_total - 2) / 2 + 4,
        rebate_bottom=plate_bottom - p.rebate_clear,
        pane_bottom=p.wood - p.notch_depth + 1,
        pane_top=side_h - p.wood + p.notch_depth - 1.5,
        pane_step=plate_bottom - p.pane_plate_clear,
    )


# --- sanity guards ---


def check(p: Params, d: Derived) -> None:
    """Raise AssertionError on any violated guard.

    Running with python -O would strip these asserts away, like any
    assert statement; the guards are part of the model's contract with
    its builder, so run the model without -O.
    """
    assert p.rows >= 1, (
        f"rows ({p.rows}) must be at least 1 — the tower holds one box"
        " per level"
    )
    assert d.base_w < d.inner_w < p.box.x, (
        f"inner_w ({d.inner_w}) must sit between the base width ({d.base_w})"
        " and the lid span"
    )
    assert d.slit_h < d.pitch, (
        f"slit_h ({d.slit_h}) must be below the level pitch ({d.pitch})"
    )
    assert p.slit_depth >= d.lid_overlap + 1.5, (
        f"slit_depth ({p.slit_depth}) must exceed the lid overlap"
        f" ({d.lid_overlap}) by at least 1.5 — the lid rims must clear"
        " the groove floors by that margin; deepen the slit or grow the"
        " opening (base_side_clear)"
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
    return contract.checked(p, derive, check)


# --- the cut list: the derived numbers as data, plus the renderer ---


@dataclass(frozen=True)
class BoardCut:
    """One board design's cut: name, quantity, and the three cut dims."""

    name: str
    qty: int
    length: float
    depth: float
    thickness: float


@dataclass(frozen=True)
class SlitSpec:
    """The slit: the housing, its margins, and the play budget."""

    height: float  # slit_h: houses the lid section
    depth: float  # slit_depth
    pitch: float  # the vertical level pitch
    first_cheek: float  # cheek_1: the first slit's bearing cheek
    lid_overlap: float  # the lid rims overlap the grooves
    rim_to_floor: float  # the rim's clearance to the groove floor
    groove_bind_margin: float  # the grooves stay looser than the base by this
    lateral_play: float  # the box's play: the tighter of base and rims
    base_side_clear: float  # the hanging base's per-side play
    rim_play: float  # the rims' play to the groove floors
    bearing_d: float  # the shoulder bears lid_overlap x this per side


@dataclass(frozen=True)
class NotchSpec:
    """The back notch and the rebate that swallows its upper strip."""

    depth: float  # notch_depth
    width: float  # notch_width: the pane fills it exactly
    rebate_bottom: float  # the rebate's stop-block line (the design's only stop block)


@dataclass(frozen=True)
class PaneSpec:
    """The back pane's cut."""

    width_below: float  # the wide lower section
    width_above: float  # the narrow upper section
    step_from_bottom: float  # the step's height from the bottom edge
    height: float  # the overall height
    thickness: float  # pane_t
    insertion_margin: float  # the slits' depth spare beyond the pane's edge reach


@dataclass(frozen=True)
class RoutingPass:
    """One board's routing passes, as the bench reads the sentence."""

    board: str  # "side board (x2)", "bottom + top boards", "pane"
    note: str  # the param-derived pass description


@dataclass(frozen=True)
class WallMount:
    """The wall-side screw and keyhole positions."""

    screw_x: float  # from the carcass centerline
    screw_spacing: float
    keyhole_z: float  # above the bottom edge
    settle: float  # keyhole_drop: the hung shelf settles this lower


@dataclass(frozen=True)
class CutList:
    """The cut list, routing pass table and wall-mount positions as data
    — the numbers the model recomputes from its parameters; trust this,
    not any written-out list."""

    carcass_w: float
    depth: float
    height: float  # side_h
    rows: int
    slit: SlitSpec
    notch: NotchSpec
    boards: tuple[BoardCut, ...]
    pane: PaneSpec
    passes: tuple[RoutingPass, ...]
    wall: WallMount


def cut_list(p: Params, d: Derived) -> CutList:
    """The cut list as data — the numbers the bench text renders."""
    rim_to_floor = p.slit_depth - d.lid_overlap
    return CutList(
        carcass_w=d.inner_w + 2 * p.wood,
        depth=d.depth,
        height=d.side_h,
        rows=p.rows,
        slit=SlitSpec(
            height=d.slit_h,
            depth=p.slit_depth,
            pitch=d.pitch,
            first_cheek=d.cheek_1,
            lid_overlap=d.lid_overlap,
            rim_to_floor=rim_to_floor,
            groove_bind_margin=rim_to_floor - p.base_side_clear,
            lateral_play=min(p.base_side_clear, rim_to_floor),
            base_side_clear=p.base_side_clear,
            rim_play=rim_to_floor,
            bearing_d=p.box.y,
        ),
        notch=NotchSpec(
            depth=p.notch_depth,
            width=d.notch_width,
            rebate_bottom=d.rebate_bottom,
        ),
        boards=(
            BoardCut(
                name="side boards",
                qty=2,
                length=d.side_h,
                depth=d.depth,
                thickness=p.wood,
            ),
            BoardCut(
                name="deck boards",
                qty=2,
                length=d.inner_w,
                depth=d.depth,
                thickness=p.wood,
            ),
        ),
        pane=PaneSpec(
            width_below=d.inner_w + 2 * (p.notch_depth - p.pane_side_clear),
            width_above=d.inner_w - 2 * p.pane_side_clear,
            step_from_bottom=d.pane_step - d.pane_bottom,
            height=d.pane_top - d.pane_bottom,
            thickness=p.pane_t,
            insertion_margin=p.slit_depth - (p.notch_depth - p.pane_side_clear),
        ),
        passes=(
            RoutingPass(
                board="side board (x2)",
                note=(
                    f"back notch — 1 rail-offset pass removing exactly"
                    f" {fmt(d.notch_width)} wide by {fmt(p.notch_depth)} deep,"
                    " edge to edge (full height); slits —"
                    f" {fmt(2 * p.rows)} passes (2 per row, offset ~{fmt(d.slit_h - p.bit_d)}),"
                    f" each {fmt(p.slit_depth)} deep, rail-guided, full depth;"
                    " hanger-plate rebate — 2 rail passes (the bit plus a"
                    f" {fmt(p.wood - p.bit_d)} shaving) across the full"
                    f" {fmt(p.wood)} width, {fmt(p.plate_emboss)} plunge, from"
                    f" its stop block at Z = {fmt(d.rebate_bottom)} to"
                    " the top edge"
                ),
            ),
            RoutingPass(
                board="bottom + top boards (identical pieces)",
                note=(
                    "back notch — 1 rail-offset pass each, removing exactly"
                    f" {fmt(d.notch_width)} wide by {fmt(p.notch_depth)}, edge to edge"
                ),
            ),
            RoutingPass(
                board="pane",
                note=(
                    "circular saw — rip to the wide lower width, crosscut"
                    " to overall height (the precision edges); jigsaw — the"
                    " two step corners, just outside the line (clearance"
                    " only, no routing)"
                ),
            ),
        ),
        wall=WallMount(
            screw_x=d.inner_w / 2 + d.plate_x,
            screw_spacing=d.inner_w + 2 * d.plate_x,
            keyhole_z=d.keyhole_z,
            settle=d.keyhole_drop,
        ),
    )


def render(c: CutList) -> list[str]:
    """The console cut list — the bench text `make echo` prints, rendered
    from the data."""
    side, deck = c.boards
    slit, notch, pane, wall = c.slit, c.notch, c.pane, c.wall
    return [
        f"carcass: {fmt(c.carcass_w)} wide x {fmt(c.depth)} deep x"
        f" {fmt(c.height)} high ({fmt(c.rows)} rows)",
        f"slit: {fmt(slit.height)} tall x {fmt(slit.depth)} deep, {fmt(slit.pitch)}"
        f" mm pitch, first cheek at Z = {fmt(slit.first_cheek)}; lid overlap"
        f" {fmt(slit.lid_overlap)}, rim to floor {fmt(slit.rim_to_floor)},"
        f" groove-bind margin"
        f" {fmt(slit.groove_bind_margin)}, lateral"
        f" play {fmt(slit.lateral_play)}"
        f" (base {fmt(slit.base_side_clear)}, rims"
        f" {fmt(slit.rim_play)}); the shoulder bears"
        f" {fmt(slit.lid_overlap)} x {fmt(slit.bearing_d)} per side",
        f"back notch: {fmt(notch.depth)} deep x {fmt(notch.width)} wide;"
        " side boards edge to edge, full height (the rebate starts at Z ="
        f" {fmt(notch.rebate_bottom)} and swallows the groove's strip above;"
        " the land runs continuous)",
        f"{side.name}: {fmt(side.qty)} x {fmt(side.length)} x"
        f" {fmt(side.depth)} x {fmt(side.thickness)}",
        f"{deck.name}: {fmt(deck.qty)} x {fmt(deck.length)} x"
        f" {fmt(deck.depth)} x {fmt(deck.thickness)}",
        f"back pane: {fmt(pane.width_below)}"
        f" wide below the step, {fmt(pane.width_above)} above,"
        f" step {fmt(pane.step_from_bottom)} from the bottom edge,"
        f" {fmt(pane.height)} tall, {fmt(pane.thickness)} thick,"
        " seating flush with the back edge, insertion margin"
        f" {fmt(pane.insertion_margin)}",
        *[f"routing, {pas.board}: {pas.note}" for pas in c.passes],
        f"wall screws: x = +/-{fmt(wall.screw_x)} from the"
        f" carcass centerline (spacing {fmt(wall.screw_spacing)}),"
        f" keyhole centers z = {fmt(wall.keyhole_z)} above the bottom edge; hung,"
        f" the shelf settles {fmt(wall.settle)} lower",
        f"plate install: mark keyhole centers z = {fmt(wall.keyhole_z)} on both"
        " rear bands, set the plates into the rebate, screw through their"
        " holes into the backing",
    ]


def echo(p: Params, d: Derived) -> list[str]:
    """render(cut_list(p, d)) — the bench text in one call."""
    return render(cut_list(p, d))


def main() -> None:
    """Print the echo."""
    p, d = checked(Params())
    for line in echo(p, d):
        print(line)


if __name__ == "__main__":
    main()
