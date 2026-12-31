"""The Assembly view's interactions and its Exploded transition — one
scripted session, the tests in definition order.

The explode ease (~300 ms) is caught mid-flight and then asserted to
settle exactly, with the camera kept through the whole transition: an
explode is a placement change, never a camera change.
"""

import json

from harness import (
    CANVAS,
    STATE,
    click_view,
    fetch,
    near,
    settled_cam,
    toggle_part,
)


def test_instance_checkbox_toggles_the_mesh(page):
    toggle_part(page, "box-8")
    st = page.evaluate(STATE)
    assert "box-8" in st["hiddenNames"], str(st)
    toggle_part(page, "box-8")
    st = page.evaluate(STATE)
    assert st["visibleCount"] == 15, str(st)


def test_wheel_zoom_replaces_the_orbit_target(page):
    target0 = page.evaluate(f"() => {CANVAS}.controls.target.toArray()")
    page.evaluate(
        """() => {
          const c = %s;
          const r = c.renderer.domElement.getBoundingClientRect();
          c.renderer.domElement.dispatchEvent(new WheelEvent('wheel', {
            deltaY: -240, clientX: r.x + r.width * 0.75, clientY: r.y + r.height * 0.3}));
        }""" % CANVAS,
    )
    page.wait_for_timeout(600)
    target1 = page.evaluate(f"() => {CANVAS}.controls.target.toArray()")
    assert not near(target0, target1, 0.5), f"{target0} -> {target1}"


def test_exploded_view_eases_settles_and_keeps_the_camera(page, base_url):
    cam0 = settled_cam(page, tol=0.0005)[:3]
    click_view(page, "Exploded")
    mid = None
    for _ in range(40):
        page.wait_for_timeout(50)
        st = page.evaluate(STATE)
        if 0 < st["progress"] < 1:
            mid = st
            break
    assert mid is not None, "the explode never showed mid-flight progress"
    assert 0 < mid["meshPos"]["top"][2] < 150, str(mid["meshPos"]["top"])
    page.wait_for_function(
        f"{CANVAS}.explodeProgress === 1", timeout=10000,
    )
    done = page.evaluate(STATE)
    offsets = json.loads(fetch(base_url + "/api/parts/top/explode-offset"))[
        "explode_offset"
    ]
    assert done["activeView"] == "Exploded", str(done)
    assert done["progress"] == 1, str(done)
    assert near(done["meshPos"]["top"], offsets, 0.01), str(done["meshPos"]["top"])
    assert near(cam0, done["cam"], 0.001), f"{cam0} -> {done['cam']}"


def test_both_camera_buttons_in_the_exploded_section(page):
    st = page.evaluate(STATE)
    assert st["hasFit"] and st["hasReset"], str(st["sidebarChildren"])
    assert st["progress"] == 1, str(st)


def test_checkboxes_active_in_the_exploded_view(page):
    toggle_part(page, "side-left")
    st = page.evaluate(STATE)
    assert "side-left" in st["hiddenNames"], str(st)
    assert st["progress"] == 1, str(st)
    toggle_part(page, "side-left")


def test_back_to_assembly_settles_to_assembled_positions(page):
    click_view(page, "Assembly")
    page.wait_for_function(f"{CANVAS}.explodeProgress === 0", timeout=10000)
    page.wait_for_timeout(400)
    st = page.evaluate(STATE)
    assert st["activeView"] == "Assembly", str(st)
    assert st["progress"] == 0, str(st)
    assert all(v == [0, 0, 0] for v in st["meshPos"].values()), str(st)
