"""The Part view: one part type alone at the origin with the step
browser — one scripted session, the tests in definition order.

The scrub walks every construction step of the side board, asserting
each label against the steps the API serves (the mesh swap is proven
at the raw slab: 12 triangles, the part's material color on every
step), with the camera kept through the whole scrub — scrubbing is
content, never camera.
"""

import json

from harness import (
    CANVAS,
    SOLO_READY,
    STATE,
    click_view,
    fetch,
    near,
    select_type,
    set_step,
    settled_cam,
    stl_bbox,
)


def test_part_view_lists_the_five_types(page):
    click_view(page, "Part")
    page.wait_for_function(SOLO_READY, timeout=30000)
    page.wait_for_timeout(150)
    st = page.evaluate(STATE)
    assert st["hasTypes"], str(st)
    assert not st["hasParts"], str(st)
    assert st["typeRadios"] == ["side", "deck", "pane", "plate", "box"], str(
        st["typeRadios"]
    )


def test_part_view_shows_exactly_one_part_near_the_origin(page, base_url):
    st = page.evaluate(STATE)
    side_min, side_max = stl_bbox(
        fetch(base_url + "/api/parts/side-left/mesh?step=12")
    )
    assert st["soloMesh"] is not None, str(st)
    assert st["visibleCount"] == 0 and len(st["hiddenNames"]) == 15, str(st)
    assert near(st["soloMesh"]["bbox"][0], side_min, 0.5), str(st["soloMesh"])
    assert near(st["soloMesh"]["bbox"][1], side_max, 0.5), str(st["soloMesh"])


def test_entering_the_part_view_auto_fits_the_part(page, base_url):
    st = page.evaluate(STATE)
    side_min, side_max = stl_bbox(
        fetch(base_url + "/api/parts/side-left/mesh?step=12")
    )
    center = [(a + b) / 2 for a, b in zip(side_min, side_max)]
    assert near(st["target"], center, 1.0), f"{st['target']} vs {center}"


def test_step_browser_at_the_finished_side_board(page, base_url):
    st = page.evaluate(STATE)
    steps = json.loads(fetch(base_url + "/api/parts/side-left/steps"))
    n = len(steps)
    assert st["hasStepper"], str(st)
    assert f"{n}/{n}" in st["steplabel"], st["steplabel"]
    assert "plate pilots drilled" in st["steplabel"], st["steplabel"]
    assert st["soloMesh"]["tris"] > 1000, str(st["soloMesh"])


def test_both_camera_buttons_in_the_part_section(page):
    st = page.evaluate(STATE)
    assert st["hasFit"] and st["hasReset"], str(st["sidebarChildren"])


def test_scrubbing_walks_every_step_and_keeps_the_camera(page, base_url):
    settled = settled_cam(page, tol=0.0005)
    cam0, target0 = settled[:3], settled[3:]
    steps = json.loads(fetch(base_url + "/api/parts/side-left/steps"))
    n = len(steps)
    labels_ok = True
    slab_ok = False
    for step in steps:
        set_step(page, step["step"])
        page.wait_for_function(
            """(s) => {
              const r = document.querySelector('shelf-viewer');
              return r.solo !== null && r.solo.step === s;
            }""",
            arg=step["step"],
            timeout=30000,
        )
        st_step = page.evaluate(STATE)
        label = st_step["steplabel"]
        if f"{step['step'] + 1}/{n}" not in label or step["label"] not in label:
            labels_ok = False
        if step["step"] == 0:  # the raw slab: 12 triangles, geometry swapped in
            slab_ok = (
                st_step["soloMesh"]["tris"] == 12
                and f"1/{n}" in label
                and "raw slab" in label
            )
            slab_color = page.evaluate(
                f"() => {CANVAS}.soloMesh.material.color.getHexString()"
            )
            slab_ok = slab_ok and slab_color == "cd853f"  # Peru, on every step
    st = page.evaluate(STATE)
    assert labels_ok, "a step's label disagreed with the API's step list"
    assert slab_ok, "the raw-slab step did not swap the mesh in"
    assert near(cam0, st["cam"], 0.001), f"{cam0} -> {st['cam']}"
    assert near(target0, st["target"], 0.001), f"{target0} -> {st['target']}"


def test_switching_type_shows_the_box_alone_and_refits(page, base_url):
    select_type(page, "box")
    page.wait_for_function(
        "document.querySelector('shelf-viewer').solo?.type === 'box'", timeout=30000
    )
    page.wait_for_timeout(150)
    st = page.evaluate(STATE)
    box_min, box_max = stl_bbox(fetch(base_url + "/api/parts/box-1/mesh?step=1"))
    box_center = [(a + b) / 2 for a, b in zip(box_min, box_max)]
    assert st["soloMesh"]["name"] == "solo-box", str(st["soloMesh"])
    assert near(st["soloMesh"]["bbox"][0], box_min, 0.5), str(st["soloMesh"])
    assert near(st["soloMesh"]["bbox"][1], box_max, 0.5), str(st["soloMesh"])
    assert "2/2" in st["steplabel"], st["steplabel"]
    assert "lid section formed" in st["steplabel"], st["steplabel"]
    assert near(st["target"], box_center, 1.0), f"{st['target']} vs {box_center}"
