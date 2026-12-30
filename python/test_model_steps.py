"""The step-yielding construction model: each part's step labels, the
monotone construction, and the identity of each final state with
model.py's parts.

The step generators cut in BUILD.md's bench order (the rebate before
the slits — one stop-block setting), while model.py cuts in code order.
Subtraction commutes, so the final solids agree on volume, center of
mass and bounding box; the builder twin's face/edge-count parity is a
topology claim that cut order can break, so identity here is
metric-level only.
"""

import pytest

import model as m
import model_steps as ms


def steps_of(part_name, **overrides):
    """The (label, shape) states of part_name at the given overrides."""
    p = m.Params()
    if overrides:
        p = m.with_overrides(p, **overrides)
    d = m.derive(p)
    m.check(p, d)
    return list(ms.STEP_MODELS[ms.step_model(part_name)](p, d))


def assert_metric_identity(a, b, what):
    assert a.volume == pytest.approx(b.volume, abs=1e-4), f"{what}: volume"
    for axis in "XYZ":
        assert getattr(a.center(), axis) == pytest.approx(
            getattr(b.center(), axis), abs=1e-6
        ), f"{what}: center of mass {axis}"
        ba, bb = a.bounding_box(), b.bounding_box()
        assert getattr(ba.min, axis) == pytest.approx(
            getattr(bb.min, axis), abs=1e-4
        ), f"{what}: bbox min {axis}"
        assert getattr(ba.max, axis) == pytest.approx(
            getattr(bb.max, axis), abs=1e-4
        ), f"{what}: bbox max {axis}"


# --- labels: the steps read like the bench order BUILD.md walks ---


def test_side_board_labels_follow_the_build_guide():
    p, d = m.checked(m.Params())
    labels = [label for label, _ in steps_of("side-left")]
    assert labels == [
        "raw slab",
        "back notch routed",
        "hanger rebate routed",
        *[f"slit {k} routed" for k in range(1, p.rows + 1)],
        "joinery drilled",
        "plate pilots drilled",
    ]


@pytest.mark.parametrize(
    "overrides,dropped",
    [
        ({"wall_mount": False}, ["hanger rebate routed", "plate pilots drilled"]),
        ({"show_dowels": False, "show_screws": False}, ["joinery drilled"]),
        (
            {"wall_mount": False, "show_dowels": False, "show_screws": False},
            ["hanger rebate routed", "joinery drilled", "plate pilots drilled"],
        ),
    ],
    ids=["freestanding", "bare-joinery", "bare"],
)
def test_side_board_toggles_drop_their_steps(overrides, dropped):
    labels = [label for label, _ in steps_of("side-left", **overrides)]
    assert all(label not in labels for label in dropped)
    assert "raw slab" in labels and "back notch routed" in labels


def test_deck_labels_follow_the_build_guide():
    assert [label for label, _ in steps_of("bottom")] == [
        "raw slab",
        "back notch routed",
        "end faces drilled",
    ]


def test_deck_bare_omits_the_end_faces():
    labels = [
        label
        for label, _ in steps_of(
            "bottom", show_dowels=False, show_screws=False
        )
    ]
    assert labels == ["raw slab", "back notch routed"]


def test_pane_labels_follow_the_build_guide():
    assert [label for label, _ in steps_of("pane")] == [
        "sheet cut to size",
        "step corners cut",
    ]


def test_plate_labels_read_like_the_stamping():
    assert [label for label, _ in steps_of("plate-left")] == [
        "base stamped",
        "crown embossed",
        "screw bores punched",
        "countersinks stamped",
    ]


def test_box_labels_read_like_the_molding():
    assert [label for label, _ in steps_of("box-1")] == [
        "lower section formed",
        "lid section formed",
    ]


def test_both_sides_and_decks_share_one_step_model():
    assert ms.step_model("side-left") == ms.step_model("side-right") == "side"
    assert ms.step_model("bottom") == ms.step_model("top") == "deck"
    assert ms.step_model("plate-left") == ms.step_model("plate-right") == "plate"
    assert ms.step_model("box-8") == "box"


def test_unknown_part_has_no_step_model():
    with pytest.raises(ValueError, match="no step model"):
        ms.step_model("mystery-part")


# --- construction: every step changes the part, routed parts only lose


@pytest.mark.parametrize(
    "part_name",
    ["side-left", "bottom", "pane"],
    ids=["side", "deck", "pane"],
)
def test_routed_parts_lose_material_monotonically(part_name):
    volumes = [s.volume for _, s in steps_of(part_name)]
    assert all(a > b for a, b in zip(volumes, volumes[1:])), volumes


def test_assembled_parts_gain_material_monotonically():
    """The plate and box build up: each step adds or stamps, so the
    volume moves every step (the bores and dishes dip it)."""
    volumes = [s.volume for _, s in steps_of("plate-left")]
    assert all(a != b for a, b in zip(volumes, volumes[1:])), volumes
    volumes = [s.volume for _, s in steps_of("box-1")]
    assert all(a < b for a, b in zip(volumes, volumes[1:])), volumes


def test_step_zero_is_the_raw_stock():
    p, d = m.checked(m.Params())
    first = steps_of("side-left")[0][1]
    assert first.volume == pytest.approx(p.wood * d.depth * d.side_h, abs=1e-4)
    first = steps_of("bottom")[0][1]
    assert first.volume == pytest.approx(d.inner_w * d.depth * p.wood, abs=1e-4)
    first = steps_of("pane")[0][1]
    lower_w = d.inner_w + 2 * (p.notch_depth - p.pane_side_clear)
    assert first.volume == pytest.approx(
        lower_w * (d.pane_top - d.pane_bottom) * p.pane_t, abs=1e-4
    )


def test_each_slit_step_removes_its_band():
    """Every slit step takes material (its two router passes), so no
    step is a no-op snapshot."""
    steps = steps_of("side-left")
    slit_volumes = [s.volume for label, s in steps if label.startswith("slit")]
    assert all(a > b for a, b in zip(slit_volumes, slit_volumes[1:]))


# --- identity: the last step is model.py's part ---


@pytest.mark.parametrize(
    "part_name,build",
    [
        ("side-left", lambda p, d: m.side_board(p, d).children[0]),
        ("bottom", lambda p, d: m.deck_board(p, d, is_top=False)),
        ("pane", lambda p, d: m.back_pane(p, d)),
        ("plate-left", lambda p, d: m.hanger_plate(p, d)),
        ("box-1", lambda p, d: m.box_placeholder(p, d)),
    ],
    ids=["side", "deck", "pane", "plate", "box"],
)
def test_final_step_is_model_pys_part(part_name, build):
    """BUILD.md's routing order and model.py's code order cut the same
    part: the last yielded state matches the algebraic part on volume,
    center of mass and bounding box."""
    p, d = m.checked(m.Params())
    final = steps_of(part_name)[-1][1]
    assert_metric_identity(final, build(p, d), part_name)


def test_side_board_final_matches_the_builder_twin():
    import model_builder as mb

    p, d = m.checked(m.Params())
    final = steps_of("side-left")[-1][1]
    assert_metric_identity(
        final, mb.side_board(p, d, with_plate=False).children[0], "side vs builder twin"
    )
