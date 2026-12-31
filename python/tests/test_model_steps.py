"""The step-yielding construction model: the gateway's contract, each
part's step labels, the monotone construction, and the meta-test that
keeps every part constructor behind the gateway.

One construction exists (model_steps.py behind @part_steps), so the old
final-vs-algebraic identity tests are gone: test_model.py's volume-exact
checks pin the finals against closed-form analytic values, and the echo
and drawing-label parity tests anchor the model against shelf.scad.
"""

import types

import pytest
from build123d import Box, BuildPart

import model as m
import model_steps as ms


def steps_of(part_name, **overrides):
    """The StepSequence of part_name at the given overrides."""
    p = m.Params()
    if overrides:
        p = m.with_overrides(p, **overrides)
    d = m.derive(p)
    m.check(p, d)
    return ms.STEP_MODELS[ms.step_model(part_name)](p, d)


# --- labels: the steps read like the bench order BUILD.md walks ---


def test_side_board_labels_follow_the_build_guide():
    p, d = m.checked(m.Params())
    labels = list(steps_of("side-left").labels)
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
    labels = list(steps_of("side-left", **overrides).labels)
    assert all(label not in labels for label in dropped)
    assert "raw slab" in labels and "back notch routed" in labels


def test_deck_labels_follow_the_build_guide():
    assert list(steps_of("bottom").labels) == [
        "raw slab",
        "back notch routed",
        "end faces drilled",
    ]


def test_deck_bare_omits_the_end_faces():
    labels = list(steps_of("bottom", show_dowels=False, show_screws=False).labels)
    assert labels == ["raw slab", "back notch routed"]


def test_pane_labels_follow_the_build_guide():
    assert list(steps_of("pane").labels) == [
        "sheet cut to size",
        "step corners cut",
    ]


def test_plate_labels_read_like_the_stamping():
    assert list(steps_of("plate-left").labels) == [
        "base stamped",
        "crown embossed",
        "screw bores punched",
        "countersinks stamped",
    ]


def test_box_labels_read_like_the_molding():
    assert list(steps_of("box-1").labels) == [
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


# --- construction: every step changes the part, routed parts only lose ---


@pytest.mark.parametrize(
    "part_name",
    ["side-left", "bottom", "pane"],
    ids=["side", "deck", "pane"],
)
def test_routed_parts_lose_material_monotonically(part_name):
    volumes = [s.volume for s in steps_of(part_name).shapes]
    assert all(a > b for a, b in zip(volumes, volumes[1:])), volumes


def test_assembled_parts_gain_material_monotonically():
    """The plate and box build up: each step adds or stamps, so the
    volume moves every step (the bores and dishes dip it)."""
    volumes = [s.volume for s in steps_of("plate-left").shapes]
    assert all(a != b for a, b in zip(volumes, volumes[1:])), volumes
    volumes = [s.volume for s in steps_of("box-1").shapes]
    assert all(a < b for a, b in zip(volumes, volumes[1:])), volumes


def test_step_zero_is_the_raw_stock():
    p, d = m.checked(m.Params())
    first = steps_of("side-left").shapes[0]
    assert first.volume == pytest.approx(p.wood * d.depth * d.side_h, abs=1e-4)
    first = steps_of("bottom").shapes[0]
    assert first.volume == pytest.approx(d.inner_w * d.depth * p.wood, abs=1e-4)
    first = steps_of("pane").shapes[0]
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


# --- the gateway: the meta-test ---


def _part_constructors(module):
    """The module's part constructors per the naming convention: every
    public *_steps callable except the part_steps gateway factory,
    cross-checked against the STEP_MODELS registry so a constructor
    cannot exist outside it (and vice versa)."""
    constructors = {
        name: obj
        for name, obj in vars(module).items()
        if not name.startswith("_")
        and name.endswith("_steps")
        and name != "part_steps"
        and callable(obj)
    }
    registered = set(module.STEP_MODELS.values())
    for name, fn in constructors.items():
        assert fn in registered, f"{name} is not registered in STEP_MODELS"
    for key, fn in module.STEP_MODELS.items():
        assert fn in constructors.values(), (
            f"STEP_MODELS[{key!r}] is not a public *_steps constructor"
        )
    return constructors


def _scan_part_constructors(module, p, d):
    """The meta-test's scan: drive every part constructor and require the
    immutable StepSequence — the public type is never a generator, so no
    consumer can hold a suspended build context."""
    for name, build in _part_constructors(module).items():
        result = build(p, d)
        assert isinstance(result, ms.StepSequence), (
            f"{name} returned {type(result).__name__} — an undecorated "
            "generator escapes the gateway"
        )
        assert not isinstance(result, types.GeneratorType), name


def test_every_part_constructor_returns_a_step_sequence():
    """The meta-test: every part constructor goes through the @part_steps
    gateway, so its public type is an immutable StepSequence — never a
    generator. An undecorated generator is mechanically rejected, not
    documented."""
    p, d = m.checked(m.Params())
    _scan_part_constructors(ms, p, d)
    seq = ms.box_steps(p, d)
    assert len(seq) == len(seq.labels) == len(seq.shapes)


def test_step_sequence_is_immutable():
    """The StepSequence exposes read-only state: attribute assignment
    raises, and iteration walks (label, shape) pairs ending at .final."""
    p, d = m.checked(m.Params())
    seq = ms.box_steps(p, d)
    with pytest.raises(AttributeError):
        seq.labels = ()
    with pytest.raises(AttributeError):
        seq.final = None
    pairs = list(seq)
    assert [label for label, _ in pairs] == list(seq.labels)
    assert [shape for _, shape in pairs] == list(seq.shapes)
    assert seq.final is seq.shapes[-1]


@pytest.fixture
def rogue_part_constructor(monkeypatch):
    """An undecorated step generator planted in the module's public API
    and its registry — exactly the authoring mistake the gateway exists
    to make impossible: a real bench-narrative generator (builder
    context, yields) that escapes @part_steps and hands consumers a bare
    generator."""
    def rogue_steps(p, d):
        with BuildPart() as rogue:
            Box(1, 1, 1)
            yield ("raw slab", rogue.part)

    monkeypatch.setattr(ms, "rogue_steps", rogue_steps, raising=False)
    monkeypatch.setitem(ms.STEP_MODELS, "rogue", rogue_steps)


def test_the_scan_flags_an_undecorated_generator(rogue_part_constructor):
    """Firing proof for the meta-test: the planted rogue is registered,
    so only its return type betrays it — a plain call yields a
    GeneratorType (the suspended-context hazard), and the scan must
    reject it, not pass it."""
    p, d = m.checked(m.Params())
    assert isinstance(ms.STEP_MODELS["rogue"](p, d), types.GeneratorType)
    with pytest.raises(AssertionError):
        _scan_part_constructors(ms, p, d)
