"""Reload preservation: the page's poll picks up a server rebuild and
the viewer's whole state survives it — one scripted session, the tests
in definition order.

The module starts in the Part view (box type, step 0), reloads there,
then returns to the Assembly view and reloads with an instance
checkbox flipped: view, type, step, camera and checkbox state must all
carry across the rebuild.
"""

import pytest

from harness import (
    SOLO_READY,
    STATE,
    click_view,
    fetch,
    near,
    post_reload,
    select_type,
    set_step,
    stl_bbox,
    toggle_part,
    wait_version,
)


@pytest.fixture(autouse=True, scope="module")
def box_center(page, booted, base_url):
    """The module's starting point: the Part view, box type, step 0 —
    the most state-loaded corner of the viewer. Returns the box mesh's
    center (the re-frame comparison in the second test)."""
    click_view(page, "Part")
    page.wait_for_function(SOLO_READY, timeout=30000)
    select_type(page, "box")
    page.wait_for_function(
        "document.querySelector('shelf-viewer').solo?.type === 'box'", timeout=30000
    )
    set_step(page, 0)
    page.wait_for_function(
        "document.querySelector('shelf-viewer').solo?.step === 0", timeout=30000
    )
    box_min, box_max = stl_bbox(fetch(base_url + "/api/parts/box-1/mesh?step=1"))
    return [(a + b) / 2 for a, b in zip(box_min, box_max)]


def test_reload_preserves_the_part_view_state_and_camera(page, base_url, box_center):
    cam0 = page.evaluate(STATE)
    before = cam0["version"]
    post_reload(base_url)
    wait_version(page, before + 1)
    page.wait_for_function(
        """() => {
          const r = document.querySelector('shelf-viewer');
          return r.solo !== null && r.solo.version === r.version;
        }""",
        timeout=30000,
    )
    page.wait_for_timeout(150)
    st = page.evaluate(STATE)
    assert st["view"] == "part", str(st)
    assert st["selectedType"] == "box" and st["stepIndex"] == 0, str(st)
    assert "1/2" in st["steplabel"], st["steplabel"]
    assert "lower section formed" in st["steplabel"], st["steplabel"]
    assert st["soloMesh"] is not None, str(st)
    assert st["solo"]["version"] == before + 1, str(st)
    assert near(cam0["cam"], st["cam"], 0.01), f"{cam0['cam']} -> {st['cam']}"
    assert near(cam0["target"], st["target"], 0.01), (
        f"{cam0['target']} -> {st['target']}"
    )


def test_leaving_the_part_view_re_frames_the_assembly(page, box_center):
    click_view(page, "Assembly")
    page.wait_for_timeout(300)
    st = page.evaluate(STATE)
    assert st["view"] == "assembly", str(st)
    assert st["visibleCount"] == 15, str(st)
    assert st["soloMesh"] is None, str(st)
    assert not near(st["target"], box_center, 5.0), str(st["target"])


def test_reload_preserves_the_assembly_checkbox_state(page, base_url):
    toggle_part(page, "box-8")
    before = page.evaluate(STATE)["version"]
    post_reload(base_url)
    wait_version(page, before + 1)
    page.wait_for_timeout(400)
    st = page.evaluate(STATE)
    assert st["view"] == "assembly", str(st)
    assert "box-8" in st["hiddenNames"], str(st)
