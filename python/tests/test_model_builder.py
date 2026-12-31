"""Geometric identity between the two build123d modes — model.py's
algebraic expressions and model_builder.py's context-manager builders.

Both modules share one parameter block, derived chain, and guard set
(model_builder imports them from model), so identity here means the two
construction styles produce the same parts: per-part volumes, centers
of mass, and bounding boxes agree within kernel fuzz — and, as the
topology test shows, the B-Rep face and edge counts match exactly. A
firing test builds a builder part at a guard-violating override (guards
skipped by calling the part functions directly) and shows the identity
comparison can fail, so a pass means something.
"""

import pytest

import model as m
import model_builder as mb

TOL = 1e-6  # kernel fuzz: rotations leave ~1e-13 deltas; 1e-6 is generous


def assert_same_part(a, b, what):
    """The same part built two ways: volume, center of mass, and
    bounding box agree within kernel fuzz."""
    assert a.volume == pytest.approx(b.volume, abs=1e-4), f"{what}: volume"
    for axis in "XYZ":
        assert getattr(a.center(), axis) == pytest.approx(
            getattr(b.center(), axis), abs=TOL
        ), f"{what}: center of mass {axis}"
        ba, bb = a.bounding_box(), b.bounding_box()
        assert getattr(ba.min, axis) == pytest.approx(
            getattr(bb.min, axis), abs=1e-4
        ), f"{what}: bbox min {axis}"
        assert getattr(ba.max, axis) == pytest.approx(
            getattr(bb.max, axis), abs=1e-4
        ), f"{what}: bbox max {axis}"


# --- part identity: every part, both modes ---


def test_side_board_identity():
    p, d = m.checked(m.Params())
    alg = m.side_board(p, d)
    bld = mb.side_board(p, d)
    assert len(alg.children) == len(bld.children)
    for what, (a, b) in zip(("board", "plate"), zip(alg.children, bld.children)):
        assert_same_part(a, b, f"side board {what}")


def test_hanger_plate_identity():
    p, d = m.checked(m.Params())
    assert_same_part(m.hanger_plate(p, d), mb.hanger_plate(p, d), "hanger plate")


@pytest.mark.parametrize("is_top", [False, True], ids=["bottom", "top"])
def test_deck_board_identity(is_top):
    p, d = m.checked(m.Params())
    assert_same_part(
        m.deck_board(p, d, is_top=is_top),
        mb.deck_board(p, d, is_top=is_top),
        f"deck board ({'top' if is_top else 'bottom'})",
    )


def test_back_pane_identity():
    p, d = m.checked(m.Params())
    assert_same_part(m.back_pane(p, d), mb.back_pane(p, d), "back pane")


def test_box_placeholder_identity():
    p, d = m.checked(m.Params())
    assert_same_part(
        m.box_placeholder(p, d), mb.box_placeholder(p, d), "box placeholder"
    )


# --- part identity at the documentation toggles ---


@pytest.mark.parametrize(
    "overrides",
    [
        {"show_dowels": False},
        {"show_screws": False},
        {"wall_mount": False},
        {"show_dowels": False, "show_screws": False, "wall_mount": False},
    ],
    ids=["no-dowels", "no-screws", "freestanding", "bare"],
)
def test_side_board_identity_at_toggles(overrides):
    """The toggle branches build the same geometry both ways: dowel and
    screw documentation, wall-mount rebate and plate, and the bare
    board."""
    p = m.with_overrides(m.Params(), **overrides)
    d = m.derive(p)
    m.check(p, d)
    assert_same_part(m.side_board(p, d), mb.side_board(p, d), f"side board {overrides}")


# --- assembly identity: every placed part and the whole view ---


def test_assembly_identity():
    p, d = m.checked(m.Params())
    alg = dict(m.assembly_parts(p, d))
    bld = dict(mb.assembly_parts(p, d))
    assert sorted(alg) == sorted(bld)
    for name in sorted(alg):
        assert_same_part(alg[name], bld[name], f"assembly {name}")


def test_exploded_assembly_identity():
    p0, d = m.checked(m.Params())
    p = m.with_overrides(p0, exploded=True)
    alg = dict(m.assembly_parts(p, d))
    bld = dict(mb.assembly_parts(p, d))
    assert sorted(alg) == sorted(bld)
    for name in sorted(alg):
        assert_same_part(alg[name], bld[name], f"exploded {name}")


def test_assembly_view_identity():
    p, d = m.checked(m.Params())
    assert_same_part(m.assembly_view(p, d), mb.assembly_view(p, d), "assembly view")


# --- topology parity: the strong identity signal ---


PART_PAIRS = [
    ("side-board", lambda p, d: m.side_board(p, d), lambda p, d: mb.side_board(p, d)),
    (
        "hanger-plate",
        lambda p, d: m.hanger_plate(p, d),
        lambda p, d: mb.hanger_plate(p, d),
    ),
    (
        "deck-board",
        lambda p, d: m.deck_board(p, d, is_top=False),
        lambda p, d: mb.deck_board(p, d, is_top=False),
    ),
    ("back-pane", lambda p, d: m.back_pane(p, d), lambda p, d: mb.back_pane(p, d)),
    (
        "box",
        lambda p, d: m.box_placeholder(p, d),
        lambda p, d: mb.box_placeholder(p, d),
    ),
]


@pytest.mark.parametrize("name,alg,bld", PART_PAIRS, ids=[pp[0] for pp in PART_PAIRS])
def test_topology_parity(name, alg, bld):
    """The two modes land on identical B-Rep topology: same face and
    edge counts per leaf solid. The kernel saw the same features, so the
    identity is stronger than matching volumes; this is the first check
    to relax to volume-only if either construction is ever reordered."""
    p, d = m.checked(m.Params())
    alg_leaves = m._leaves(alg(p, d))
    bld_leaves = m._leaves(bld(p, d))
    assert len(alg_leaves) == len(bld_leaves)
    for a, b in zip(alg_leaves, bld_leaves):
        assert len(a.faces()) == len(b.faces()), f"{name}: face count"
        assert len(a.edges()) == len(b.edges()), f"{name}: edge count"


# --- firing proofs ---


def test_identity_check_fires():
    """Firing proof: a builder board built at a guard-violating override
    (slit_depth past notch_depth, guards skipped by calling the part
    functions directly) differs in volume from the default board — the
    identity comparison is a real check, not a tautology."""
    p, d = m.checked(m.Params())
    p2 = m.with_overrides(m.Params(), slit_depth=9.5)
    d2 = m.derive(p2)
    alg = m.side_board(p, d).children[0]
    bld = mb.side_board(p2, d2, with_plate=False).children[0]
    assert abs(alg.volume - bld.volume) > 0.1


def test_builder_slit_cheeks_are_planar_faces():
    """The same B-Rep query the algebraic suite makes, run unchanged
    against the builder board: every slit's bearing cheek is a planar
    face at its exact height. Queries see kernel geometry, not
    construction style."""
    p, d = m.checked(m.Params())
    board = mb.side_board(p, d, with_plate=False).children[0]
    up = [
        f
        for f in board.faces()
        if (f.normal_at().X, f.normal_at().Y, f.normal_at().Z) == (0, 0, 1)
    ]
    floors = {round(f.center().Z, 6) for f in up}
    for k in range(p.rows):
        assert round(d.cheek_1 + k * d.pitch, 6) in floors
