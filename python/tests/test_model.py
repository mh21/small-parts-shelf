"""pytest port of every firing-verified assert in shelf.scad.

Two layers, mirroring the OpenSCAD verification culture:

- The parameter guards: each of shelf.scad's assert() lines is a check()
  call here, and every guard has a firing test at an isolating override —
  a violating Params that passes the earlier guards, so the pytest proves
  the right assert speaks. Two guards are subsumed by earlier ones in the
  reachable parameter space (the crown-fits-plate and the top-slit-merge
  bounds): their overrides trip an earlier guard, so their firing tests
  additionally check the guard's own predicate directly.

- The B-Rep geometry checks: the engagement, straddle, pane and depth
  properties the OpenSCAD suite verified by parsing exported STL vertices,
  queried here in-process on the exact kernel geometry (faces(), volume,
  bounding boxes, boolean intersections). Each check also has a firing
  test at a perturbed geometry, proving the check can fail.

The echo parity test runs the OpenSCAD original and compares its echo
against this model's — with one construction left, it and the
drawing-label parity are THE anchors keeping the Python model and
shelf.scad in lockstep. Both are skipped when openscad is not on PATH.
"""

import math
import shutil
import subprocess
from pathlib import Path

import pytest
from build123d import Align, Box, Compound, Cylinder, GeomType, Pos, Rot, Vector

import model as m
import model_steps as ms

REPO = Path(__file__).resolve().parents[2]  # python/tests/ -> repo root
TOL = 1e-6  # kernel fuzz: rotations leave ~1e-13 deltas; 1e-6 is generous


def normal(face):
    """normal_at() as a plain tuple — it returns a Vector that never
    compares equal to a tuple, so every normal check goes through here.
    Rounded to kill the ~1e-17 fuzz rotated faces carry."""
    n = face.normal_at()
    return (round(n.X, 9), round(n.Y, 9), round(n.Z, 9))


def volume(shape):
    """Intersection volume helper: 0 for disjoint solids."""
    try:
        return shape.volume
    except Exception:
        return 0.0


def solid(part):
    """The first leaf solid of a (placed) part."""
    if isinstance(part, Compound) and part.children:
        return part.children[0]
    return part


def checked_at(**overrides):
    """derive + check at an override — raises AssertionError like the .scad."""
    p = m.with_overrides(m.Params(), **overrides)
    d = m.derive(p)
    m.check(p, d)
    return p, d


# --- parameter guards: defaults pass ---


def test_guards_pass_at_defaults():
    p = m.Params()
    m.check(p, m.derive(p))  # no AssertionError


# --- parameter guards: firing verification at isolating overrides ---


GUARD_FIRINGS = [
    # (name, overrides, message fragment matched in the AssertionError)
    ("inner_w between sections", {"base_side_clear": 10}, "must sit between the base width"),
    ("slit below pitch", {"slit_top_clear": 40}, "must be below the level pitch"),
    ("bearing strip", {"slit_depth": 8}, "the bearing strip under the"),
    ("groove-bind ordering", {"step": 9.5, "base_side_clear": 2.5}, "the grooves bind first"),
    ("insertion guard", {"pane_side_clear": 0, "slit_depth": 8.5}, "the pane's back-entry"),
    ("slits merge into notch", {"slit_depth": 9.5}, "the slits merge into the back notch"),
    ("rear rim", {"notch_depth": 14, "slit_depth": 14}, "the rear rim"),
    ("dowel depth", {"dowel_depth_side": 15}, "the side board's dowel depth"),
    ("plate under top", {"plate_len": 62}, "must stay 5 mm below the board top"),
    ("plate fits stock", {"plate_w": 19}, "must fit the full stock thickness"),
    ("screw rims in stadium", {"plate_screw_spacing": 40}, "stadium outline with margin"),
    ("rebate swallows groove", {"pane_t": 4}, "swallow the groove's full width"),
    ("crown thickness", {"plate_t": 3}, "the crown is their difference"),
    ("stock under rebate", {"plate_emboss": 4}, "under its floor"),
    ("bit within stock", {"bit_d": 19}, "bit within the stock width"),
    ("deck pilot within screw", {"screw_pilot_d": 5}, "must not exceed the screw shank"),
    ("deck pilots apart", {"screw_pilot_depth": 200}, "must stay apart"),
    ("band pilot within plate bore", {"plate_screw_pilot_d": 4}, "must not exceed the plate's screw hole"),
    ("csk mouth exceeds bore", {"csk_d": 3}, "must exceed the bore"),
    ("dish bottoms in base", {"csk_d": 6}, "bottom inside the flat base"),
    ("upper dish clears crown", {"plate_screw_spacing": 32}, "upper dish must sit clear of the crown"),
    ("lower dish clears crown", {"keyhole_off": 15}, "lower dish must sit clear of the crown"),
    ("screws straddle slit", {"slit_top_clear": 10}, "straddle the top slit"),
    ("plate above rebate start", {"rebate_clear": -5}, "the whole plate rides the rebate"),
    ("merge below second-top slit", {"rebate_clear": 25}, "second-top slit's ceiling"),
    ("pane heights ordered", {"pane_plate_clear": 1000}, "pane heights out of order"),
    # subsumed guards: the override trips an earlier guard first
    ("nailing land (subsumed)", {"notch_depth": 4}, None),
    ("crown fits inside plate (subsumed)", {"keyhole_total": 30}, None),
    ("top slit merges into rebate (subsumed)", {"plate_len": 20}, None),
]


@pytest.mark.parametrize("name,overrides,fragment", GUARD_FIRINGS, ids=[g[0] for g in GUARD_FIRINGS])
def test_guard_fires_at_isolating_override(name, overrides, fragment):
    # subsumed guards (fragment None) trip an earlier guard at this
    # override; their own predicates are firing-verified separately
    if fragment is None:
        with pytest.raises(AssertionError):
            checked_at(**overrides)
    else:
        with pytest.raises(AssertionError, match=fragment):
            checked_at(**overrides)


def test_nailing_land_predicate_fires():
    """The nailing-land guard is subsumed by the bearing-strip bound in
    the reachable space (notch_depth >= slit_depth >= lid_overlap + 1.5,
    far above 5); its own condition must still be false-able."""
    p = m.Params(notch_depth=4)
    d = m.derive(p)
    assert p.notch_depth < 5, "the nailing-land predicate can never fire"


def test_crown_fit_predicate_fires():
    """The crown-fits-plate guard is subsumed by the dish-crown guards in
    the reachable space; its own condition must still be false-able."""
    p = m.Params(keyhole_total=30)
    d = m.derive(p)
    assert (
        d.pad_mid + d.pad_half > d.plate_bottom + p.plate_len - 1
    ), "the crown-fits predicate can never fire — it guards nothing"


def test_top_merge_predicate_fires():
    """The top-slit-merge guard is subsumed by the crown-fit guard in the
    reachable space; its own condition must still be false-able."""
    p = m.Params(plate_len=20)
    d = m.derive(p)
    assert (
        d.rebate_bottom + p.merge_margin > d.cheek_1 + (p.rows - 1) * d.pitch
    ), "the top-merge predicate can never fire — it guards nothing"


# --- volumes: the silent no-op boolean trap's tripwire ---


def side_board_analytic_volume(p, d):
    return (
        p.wood * d.depth * d.side_h
        # the groove's exclusive span: its full-height cut minus the
        # rebate's swallow above the start line (the rebate cuts at
        # least the groove's width through the full stock thickness)
        - d.notch_width * p.notch_depth * d.rebate_bottom
        - p.plate_emboss * p.wood * (d.side_h - d.rebate_bottom)
        - p.rows * d.slit_h * p.slit_depth * d.depth
        # each lower slit's cut overlaps the groove (same depth, the
        # groove's width); the top slit overlaps the rebate instead
        + (p.rows - 1) * d.slit_h * p.slit_depth * d.notch_width
        + d.slit_h * p.slit_depth * p.plate_emboss
        - 4 * math.pi * (p.dowel_d / 2) ** 2 * p.dowel_depth_side
        - 4 * math.pi * (p.screw_d / 2) ** 2 * p.wood
        - 2 * math.pi * (p.plate_screw_pilot_d / 2) ** 2 * p.plate_pilot_depth
    )


def test_side_board_volume_exact():
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    assert abs(board.volume - side_board_analytic_volume(p, d)) < 1e-4


def keyhole_open_analytic_area(p, d):
    """Entry circle + slot hull - their overlap, in closed form."""
    a = p.keyhole_d / 2
    r = p.keyhole_slot_w / 2
    sep = d.keyhole_drop - p.keyhole_slot_w / 2  # circle-center separation
    t_star = math.sqrt(a * a - r * r)
    e_rect = (
        p.keyhole_slot_w * t_star
        + a * a * math.asin(1.0)
        - (t_star * math.sqrt(a * a - t_star * t_star) + a * a * math.asin(t_star / a))
    )
    overlap = e_rect + math.pi * r * r / 2
    slot_hull = sep * p.keyhole_slot_w + math.pi * r * r
    return math.pi * a * a + slot_hull - overlap


def test_plate_volume_exact():
    p, d = m.checked(m.Params())
    plate = ms.hanger_plate_steps(p, d).final
    sep = d.keyhole_drop - p.keyhole_slot_w / 2
    stadium = (p.plate_len - p.plate_w) * p.plate_w + math.pi * (p.plate_w / 2) ** 2
    channel = sep * p.keyhole_d + math.pi * (p.keyhole_d / 2) ** 2
    pad = p.plate_w * (p.keyhole_total + 6) - 4 * (16 - math.pi * 4)
    dish_depth = (p.csk_d - p.plate_screw_d) / 2
    frustum = (
        math.pi
        * dish_depth
        / 3
        * (
            (p.csk_d / 2) ** 2
            + (p.csk_d / 2) * (p.plate_screw_d / 2)
            + (p.plate_screw_d / 2) ** 2
        )
    )
    # the bore passes through its dish: subtract the union, not both
    bore_dish = (
        math.pi * (p.plate_screw_d / 2) ** 2 * p.plate_t
        + frustum
        - math.pi * (p.plate_screw_d / 2) ** 2 * dish_depth
    )
    expected = (
        (stadium - channel) * p.plate_t
        + (pad - keyhole_open_analytic_area(p, d)) * (p.plate_emboss - p.plate_t)
        - 2 * bore_dish
    )
    assert abs(plate.volume - expected) < 1e-4


def test_deck_board_volume_exact():
    p, d = m.checked(m.Params())
    deck = ms.deck_board_steps(p, d).final
    expected = (
        d.inner_w * d.depth * p.wood
        - d.notch_width * p.notch_depth * d.inner_w
        - 4 * math.pi * (p.dowel_d / 2) ** 2 * p.dowel_depth_deck
        - 4 * math.pi * (p.screw_pilot_d / 2) ** 2 * p.screw_pilot_depth
    )
    assert abs(deck.volume - expected) < 1e-4


def test_pane_volume_exact():
    p, d = m.checked(m.Params())
    pane = ms.back_pane_steps(p, d).final
    lower_w = d.inner_w + 2 * (p.notch_depth - p.pane_side_clear)
    total_h = d.pane_top - d.pane_bottom
    step_y = d.pane_step - d.pane_bottom
    expected = (
        lower_w * total_h * p.pane_t
        - 2 * p.notch_depth * (total_h - step_y) * p.pane_t
    )
    assert abs(pane.volume - expected) < 1e-4


def test_box_placeholder_volume_exact():
    p, d = m.checked(m.Params())
    box = ms.box_steps(p, d).final
    expected = (p.box.x - 2 * p.step) * p.box.y * d.lower_h + p.box.x * p.box.y * (
        p.box.z - d.lower_h
    )
    assert abs(box.volume - expected) < 1e-4


# --- slit geometry: exact planar faces (the comparison's core win) ---


def up_faces(board):
    return [f for f in board.faces() if normal(f) == (0, 0, 1)]


def down_faces(board):
    return [f for f in board.faces() if normal(f) == (0, 0, -1)]


def test_all_slit_cheeks_are_planar_faces():
    """Every slit's bearing cheek is a real planar face at its exact
    height — the query that replaced the STL vertex parse."""
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    floors = {round(f.center().Z, 6) for f in up_faces(board)}
    for k in range(p.rows):
        assert round(d.cheek_1 + k * d.pitch, 6) in floors


def test_all_slit_ceilings_are_planar_faces():
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    ceilings = {round(f.center().Z, 6) for f in down_faces(board)}
    for k in range(p.rows):
        assert round(d.cheek_1 + k * d.pitch + d.slit_h, 6) in ceilings


def test_slit_floor_depth():
    """Each cheek face spans exactly slit_depth into the thickness."""
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    cheek_z = round(d.cheek_1, 6)
    cheeks = [f for f in up_faces(board) if round(f.center().Z, 6) == cheek_z]
    assert cheeks, "the first slit's cheek face is missing"
    bb = cheeks[0].bounding_box()
    assert abs(bb.max.X - p.slit_depth) < TOL
    assert bb.min.X == pytest.approx(0, abs=TOL)


def test_normal_at_returns_a_vector():
    """The comparison's documented trap: normal_at() returns a Vector that
    never compares equal to a tuple — an == (0, 0, 1) check silently never
    fires. Every normal check in this suite goes through normal()."""
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    face = up_faces(board)[0]
    assert face.normal_at() != (0, 0, 1)  # the tuple comparison is always False
    assert face.normal_at() == Vector(0, 0, 1)
    assert normal(face) == (0, 0, 1)


# --- engagement: the boxes ride the slits ---


def assembled_parts():
    p, d = m.checked(m.Params())
    return p, d, dict(ms.assembly_parts(p, d))


def test_boxes_clear_the_carcase():
    """Every seated box intersects no board and the pane with zero volume:
    the lid rims sit inside the slit voids, the shoulders ride the cheeks,
    the hanging bases clear everything below."""
    p, d, parts = assembled_parts()
    solids = {k: solid(v) for k, v in parts.items()}
    for k in range(1, p.rows + 1):
        for other in ("side-left", "side-right", "bottom", "top", "pane"):
            assert volume(solids[f"box-{k}"] & solids[other]) < 1e-6, (
                f"box {k} interferes with {other}"
            )


def test_boxes_seat_on_the_cheeks():
    """Each box's step plane (the lid section's underside) rests exactly on
    its slit's cheek plane."""
    p, d, parts = assembled_parts()
    for k in range(1, p.rows + 1):
        box = solid(parts[f"box-{k}"])
        # the step plane is the lid section's bottom face: a down-facing
        # planar face at the cheek height, at the lid's x span
        step_faces = [
            f
            for f in box.faces()
            if normal(f) == (0, 0, -1)
            and abs(f.center().Z - (d.cheek_1 + (k - 1) * d.pitch)) < TOL
        ]
        assert step_faces, f"box {k} has no step plane at its cheek"


def test_box_top_clearance_is_slit_top_clear():
    """The lid section's top clears the slit ceiling by slit_top_clear."""
    p, d, parts = assembled_parts()
    box = solid(parts["box-1"])
    lid_top = max(f.center().Z for f in up_faces(box))
    assert lid_top == pytest.approx(d.cheek_1 + p.lid_h, abs=TOL)
    assert (d.cheek_1 + d.slit_h) - lid_top == pytest.approx(p.slit_top_clear, abs=TOL)


def test_box_seating_check_fires_when_mis_seated():
    """Firing proof for the engagement check: a box seated 1 mm too deep
    dips its shoulder into the cheek and the check must catch it."""
    p, d = m.checked(m.Params())
    parts = dict(ms.assembly_parts(p, d))
    board = solid(parts["side-left"])
    box = solid(parts["box-1"])
    assert volume(box & board) < 1e-6  # seated correctly: no interference
    dropped = box.moved(Pos(0, 0, -1))
    assert volume(dropped & board) > 0  # mis-seated: the check fires


def test_boxes_stop_on_the_pane():
    """Each box's back face lands on the pane's front face — the pane is
    the travel stop — and the box front sits front_recess behind the
    carcass front."""
    p, d, parts = assembled_parts()
    pane = solid(parts["pane"])
    pane_front = pane.bounding_box().max.Y
    for k in range(1, p.rows + 1):
        box = solid(parts[f"box-{k}"])
        assert box.bounding_box().min.Y == pytest.approx(pane_front, abs=1e-4)
        assert box.bounding_box().max.Y == pytest.approx(
            d.depth - p.front_recess, abs=1e-4
        )


# --- the pane: seating and step ---


def test_pane_fits_the_continuous_rear_void():
    """The assembled pane interferes with no board: its wide section rides
    the continuous rear void (the full-height groove, deepened by the
    rebate above its start line), its narrow upper section passes
    between the sides' inner faces."""
    p, d, parts = assembled_parts()
    pane = solid(parts["pane"])
    for other in ("side-left", "side-right", "bottom", "top"):
        assert volume(pane & solid(parts[other])) < 1e-6, f"pane binds {other}"


def test_pane_back_is_flush():
    """The pane's back face sits at the carcass back plane (y = 0): the
    exact-fit, flush-back property."""
    p, d, parts = assembled_parts()
    pane = solid(parts["pane"])
    assert pane.bounding_box().min.Y == pytest.approx(0, abs=1e-4)
    assert pane.bounding_box().max.Y == pytest.approx(d.notch_width, abs=1e-4)


def test_pane_step_clears_the_plate():
    """The pane's step sits pane_plate_clear below the plate's bottom
    edge, riding the continuous land up to it."""
    p, d, parts = assembled_parts()
    pane = solid(parts["pane"])
    plate = parts["side-right"].children[1]
    assert plate.bounding_box().min.Z - d.pane_step == pytest.approx(
        p.pane_plate_clear, abs=1e-4
    )
    # the pane's step plane is real geometry: its upper narrow section
    # starts exactly at pane_step
    assert pane.bounding_box().max.Z > d.pane_step > pane.bounding_box().min.Z


def test_pane_fit_check_fires_when_shifted():
    """Firing proof: a pane shifted 1 mm sideways collides with a side
    board's groove floor and the fit check must catch it."""
    p, d = m.checked(m.Params())
    parts = dict(ms.assembly_parts(p, d))
    pane = solid(parts["pane"])
    for other in ("side-left", "side-right"):
        assert volume(pane & solid(parts[other])) < 1e-6
    shifted = pane.moved(Pos(1, 0, 0))
    assert volume(shifted & solid(parts["side-right"])) > 0


# --- the plate: straddle and keyhole ---


def test_plate_screws_land_in_the_webs():
    """The plate's fastening screws straddle the top slit: their rim
    cylinders touch none of the slit's void (the rims land in solid web
    material on both sides of the slit)."""
    p, d = m.checked(m.Params())
    top_slit = ms.slit_cuts(p, d)[-1]
    for dz in (p.plate_screw_spacing / 2, -p.plate_screw_spacing / 2):
        z = d.plate_bottom + p.plate_len / 2 + dz
        rim = (
            Pos(p.wood / 2, -1, z)
            * Rot(-90, 0, 0)
            * Cylinder(
                p.plate_screw_d / 2,
                p.plate_emboss + p.plate_pilot_depth + 1,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        )
        assert volume(rim & top_slit) < TOL, f"screw rim at z={z} enters the slit void"


def test_straddle_check_fires_on_the_slit_center():
    """Firing proof: a screw placed on the slit's center (the straddling
    bound violated) lands its rim in the void and the check must catch
    it."""
    p, d = m.checked(m.Params())
    top_slit = ms.slit_cuts(p, d)[-1]
    z = d.plate_bottom + p.plate_len / 2  # the plate's midpoint = the slit center
    rim = (
        Pos(p.wood / 2, -1, z)
        * Rot(-90, 0, 0)
        * Cylinder(
            p.plate_screw_d / 2,
            p.plate_emboss + p.plate_pilot_depth + 1,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
    )
    assert volume(rim & top_slit) > 0


def test_keyhole_apex_vertices():
    """The keyhole's apex sits exactly keyhole_drop above the entry
    center; its bottom is the entry circle's lowest point (the vertex
    checks the OpenSCAD model made on its exported outline)."""
    p, d = m.checked(m.Params())
    kh = ms.keyhole_opening_2d(p, d)
    bb = kh.bounding_box()
    assert bb.max.Y == pytest.approx(d.keyhole_z + d.keyhole_drop, abs=TOL)
    assert bb.min.Y == pytest.approx(d.keyhole_z - p.keyhole_d / 2, abs=TOL)
    assert bb.min.X == pytest.approx(p.wood / 2 - p.keyhole_d / 2, abs=TOL)
    assert bb.max.X == pytest.approx(p.wood / 2 + p.keyhole_d / 2, abs=TOL)


def test_plate_crown_flush_with_back_plane():
    """The crown's back face lands on the wood's back plane (y = 0) and
    the base rides the rebate floor (y = plate_emboss): the whole back is
    coplanar."""
    p, d = m.checked(m.Params())
    plate = ms.hanger_plate_steps(p, d).final
    bb = plate.bounding_box()
    assert bb.min.Y == pytest.approx(0, abs=TOL)
    assert bb.max.Y == pytest.approx(p.plate_emboss, abs=TOL)


# --- the merge: slits open into the rear void ---


def test_every_slit_merges_into_the_rear_void():
    """Each slit's cut overlaps the notch/rebate cut: the voids merge with
    no material web behind any slit (the parameter guards encode this;
    the geometry confirms it)."""
    p, d = m.checked(m.Params())
    notch = ms.notch_cut(p, d)
    rebate = ms.rebate_cut(p, d)
    for k, slit in enumerate(ms.slit_cuts(p, d)):
        rear = rebate if k == p.rows - 1 else notch
        assert volume(slit & rear) > 0, f"slit {k + 1} does not merge into the rear void"


def test_merge_check_fires_when_disconnected():
    """Firing proof: a rebate cut raised clear of the top slit leaves the
    slit unmerged and the merge check must catch it."""
    p, d = m.checked(m.Params())
    top_slit = ms.slit_cuts(p, d)[-1]
    raised = ms.rebate_cut(p, d).moved(Pos(0, 0, 100))
    assert volume(top_slit & raised) < TOL


# --- the full-height notch: identity with the stopped construction ---


def stopped_notch_cut(p, d):
    """The pre-simplification notch cut: the same groove, stopped at the
    rebate's start line (where the pane steps at the default clearances)
    instead of running edge to edge."""
    return Pos(-1, -1, -1) * Box(
        p.notch_depth + 1,
        d.notch_width + 1,
        d.rebate_bottom + 1,
        align=(Align.MIN, Align.MIN, Align.MIN),
    )


def test_full_height_notch_matches_the_stopped_construction(monkeypatch):
    """The identity the full-height notch rests on: the pane groove runs
    edge to edge, yet the pre-simplification construction — the notch
    stopped at the rebate's start line — produced the same solid, because
    the plate rebate, cut from the same line at the same depth setting
    and at least the groove's width, had already removed every cubic
    millimetre the groove's extension cuts (the asserted
    plate_emboss >= notch_width). The stopped construction is rebuilt
    test-locally and symmetric-differenced against the shipped part:
    both directions empty. The companion firing test certifies the
    patch mechanism can produce a difference when the rebate is
    missing, so this pass is not vacuous."""
    p, d = m.checked(m.Params())
    new = ms.side_board_steps(p, d).final
    monkeypatch.setattr(ms, "notch_cut", lambda p, d: stopped_notch_cut(p, d))
    old = ms.side_board_steps(p, d).final
    assert volume(new - old) < 1e-6, (
        "the stopped construction kept wood the full-height groove cuts"
    )
    assert volume(old - new) < 1e-6, (
        "the full-height groove cuts wood the stopped construction kept"
    )


def test_notch_identity_check_fires_without_the_rebate(monkeypatch):
    """Firing proof: drop the rebate (wall_mount off) and the identity
    breaks — the full-height groove cuts wood the stopped construction
    kept, so the symmetric difference goes solid. The identity lives in
    the rebate's subsumption, exactly what plate_emboss >= notch_width
    guards."""
    p = m.with_overrides(m.Params(), wall_mount=False)
    d = m.derive(p)
    new = ms.side_board_steps(p, d).final
    monkeypatch.setattr(ms, "notch_cut", lambda p, d: stopped_notch_cut(p, d))
    old = ms.side_board_steps(p, d).final
    # the groove removes strictly more wood: the stopped board keeps E
    # minus the top slit's band, so the difference runs old -> new
    assert old.volume > new.volume, "the stopped construction must keep wood here"
    assert volume(old - new) > 1.0


# --- dowels: blind depths ---


def test_side_board_dowel_holes_stay_blind():
    """The side board's dowel holes leave dowel_cover of stock over the
    outer face: each hole bottoms on a planar face at dowel_depth_side,
    and the outer face (x = wood) carries no dowel-sized openings — only
    the screw through-holes pierce it."""
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    # hole bottoms: planar faces with -X normals at the hole depth
    bottoms = [
        f
        for f in board.faces()
        if normal(f) == (-1, 0, 0)
        and abs(f.center().X - p.dowel_depth_side) < TOL
    ]
    assert len(bottoms) == 4  # two corner zones x two dowel holes
    # the outer face is one intact rectangle pierced only by the four
    # screw through-holes, each at the screw's diameter
    rear = [
        f
        for f in board.faces()
        if normal(f) == (1, 0, 0) and abs(f.center().X - p.wood) < TOL
    ]
    assert len(rear) == 1
    circles = [e for e in rear[0].edges() if e.geom_type == GeomType.CIRCLE]
    assert len(circles) == 4
    assert {round(e.radius, 6) for e in circles} == {round(p.screw_d / 2, 6)}


def test_dowel_blind_check_fires_when_pierced():
    """Firing proof: a dowel hole drilled to full thickness opens a
    circle edge on the rear face and the check must catch it."""
    p, d = m.checked(m.Params())
    board = ms.side_board_steps(p, d).final
    pierced = board - (
        Pos(-1, p.dowel_yf[0] * d.depth, p.wood / 2)
        * Rot(0, 90, 0)
        * Cylinder(
            p.dowel_d / 2,
            p.wood + 2,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
    )
    rear = [
        f
        for f in pierced.faces()
        if normal(f) == (1, 0, 0) and abs(f.center().X - p.wood) < TOL
    ]
    assert len(rear) == 1
    assert any(e.geom_type == GeomType.CIRCLE for e in rear[0].edges())


# --- the exploded toggle and the net layout ---


def test_exploded_displacements():
    """The toggle spreads every part along its true removal axis: sides
    outward, top up, bottom down, boxes forward, pane back."""
    p0, d = m.checked(m.Params())
    p = m.with_overrides(p0, exploded=True)
    parts = dict(ms.assembly_parts(p, d))
    assert solid(parts["bottom"]).bounding_box().max.Z == pytest.approx(
        -150 + p0.wood, abs=TOL
    )
    assert solid(parts["top"]).bounding_box().max.Z == pytest.approx(
        d.side_h + 150, abs=TOL
    )
    assert solid(parts["side-left"]).bounding_box().max.X == pytest.approx(
        -150, abs=TOL
    )
    assert solid(parts["side-right"]).bounding_box().min.X == pytest.approx(
        d.inner_w + 150, abs=TOL
    )
    assert solid(parts["box-1"]).bounding_box().min.Y == pytest.approx(
        d.notch_width + 150, abs=TOL
    )
    assert solid(parts["pane"]).bounding_box().max.Y == pytest.approx(
        d.notch_width - 150, abs=1e-4
    )


def test_net_ring_order_and_gaps():
    """The net lays the boards out in ring order — side, bottom, side,
    top — with net_gap between neighbors, every routed face up, the pane
    behind the bottom board, and the top board inner-face-up."""
    p, d = m.checked(m.Params())
    parts = dict(ms.net_parts(p, d))
    left = solid(parts["side-left"]).bounding_box()
    bottom = solid(parts["bottom"]).bounding_box()
    right = solid(parts["side-right"]).bounding_box()
    top = solid(parts["top"]).bounding_box()
    pane = solid(parts["pane"]).bounding_box()
    # ring order with the presentation gap
    assert bottom.min.X == pytest.approx(0, abs=1e-4)
    assert bottom.max.X == pytest.approx(d.inner_w, abs=1e-4)
    assert left.max.X == pytest.approx(-p.net_gap, abs=1e-4)
    assert left.min.X == pytest.approx(-p.net_gap - d.side_h, abs=1e-4)
    assert right.min.X == pytest.approx(d.inner_w + p.net_gap, abs=1e-4)
    assert right.max.X == pytest.approx(d.inner_w + p.net_gap + d.side_h, abs=1e-4)
    assert top.min.X == pytest.approx(
        d.inner_w + d.side_h + 2 * p.net_gap, abs=1e-4
    )
    # every board lies flat in one stock thickness, routed face up:
    # the inner face is the top plane of each panel
    for bb in (left, right):
        assert bb.min.Z == pytest.approx(0, abs=1e-4)
        assert bb.max.Z == pytest.approx(p.wood, abs=1e-4)
    # the pane sits behind the bottom board, lifted 1 mm, front face up
    assert pane.max.Y == pytest.approx(-p.net_gap, abs=1e-4)
    assert pane.min.Z == pytest.approx(1, abs=1e-4)
    assert pane.max.Z == pytest.approx(1 + p.pane_t, abs=1e-4)


# --- echo parity with the OpenSCAD original ---


def _openscad_echo(tmp_path, args=()):
    exe = shutil.which("openscad")
    if exe is None:
        return None
    out = subprocess.run(
        [exe, "-o", str(tmp_path / "parity.png"), *args, str(REPO / "shelf.scad")],
        capture_output=True,
        text=True,
        timeout=300,
    )
    lines = []
    for line in (out.stdout + out.stderr).splitlines():
        if line.startswith("ECHO: "):
            lines.append(line[len("ECHO: "):].strip('"'))
    return lines


@pytest.mark.skipif(shutil.which("openscad") is None, reason="openscad not on PATH")
def test_echo_parity_with_openscad(tmp_path):
    """The Python model's echo matches the OpenSCAD render echo line for
    line — the cut list, the routing table, and the wall-screw positions
    all agree between the two implementations."""
    p, d = m.checked(m.Params())
    py_lines = m.echo(p, d)
    scad_lines = _openscad_echo(tmp_path)
    assert scad_lines, "openscad produced no echo"
    assert py_lines == scad_lines


DRAWING_SHEETS = [
    ("side", "side-drawing"),
    ("side-rear", "side-rear-drawing"),
    ("deck", "deck-drawing"),
    ("pane", "pane-drawing"),
]


@pytest.mark.skipif(shutil.which("openscad") is None, reason="openscad not on PATH")
@pytest.mark.parametrize("sheet,part", DRAWING_SHEETS, ids=[s for s, _ in DRAWING_SHEETS])
def test_drawing_label_parity_with_openscad(sheet, part, tmp_path):
    """Every dimension label on the Python sheet matches the OpenSCAD
    drawing's dim set — both sheets annotate the same model with the
    same param-derived values."""
    import drawings

    p, d = m.checked(m.Params())
    py_labels = drawings.SHEETS[sheet](p, d).labels
    scad_lines = _openscad_echo(tmp_path, [f"-D", f'part="{part}"'])
    scad_labels = [
        line[len("dim: ") :] for line in scad_lines if line.startswith("dim: ")
    ]
    assert scad_labels, f"openscad produced no dim echo for {part}"
    assert sorted(py_labels) == sorted(scad_labels)
