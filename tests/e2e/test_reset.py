"""Reset view: the camera homes onto the currently visible content in
the three 3D views — one scripted session, the tests in definition
order.

In Assembly the baseline is RECORDED (the settled fresh-boot pose —
reset must land exactly back on it). In Exploded and Part the baseline
is the fit derivation's expectation (the home direction at the framed
distance of the CURRENT content — exploded parts or the solo part),
because that content was never itself booted. The explode state is a
view property, not a camera property: reset in Exploded keeps it.
"""

import json

from harness import (
    CANVAS,
    SOLO_READY,
    STATE,
    VISIBLE_BOX,
    angle_deg,
    bbox_center_span,
    cam_dir,
    click_reset,
    click_view,
    expected_home_pose,
    fetch,
    near,
    orbit_away,
    settled_cam,
    stl_bbox,
)


def test_reset_in_assembly_lands_the_fresh_boot_pose(page):
    boot_pose = settled_cam(page)
    orbit_away(page)
    orbitted = settled_cam(page)
    off = angle_deg(cam_dir(orbitted), cam_dir(boot_pose))
    assert off > 20.0, f"the orbit moved only {off:.1f} deg off home"
    click_reset(page)
    homed = settled_cam(page)
    assert near(homed[:3], boot_pose[:3], 0.5), f"{homed} vs {boot_pose}"
    assert near(homed[3:], boot_pose[3:], 0.5), f"{homed} vs {boot_pose}"


def test_reset_in_exploded_homes_and_keeps_the_explode(page, base_url):
    click_view(page, "Exploded")
    page.wait_for_function(f"{CANVAS}.explodeProgress === 1", timeout=10000)
    box = page.evaluate(VISIBLE_BOX)
    center, span = bbox_center_span(box["mins"], box["maxs"])
    exp_boot = settled_cam(page)
    exp_cam, exp_target, _ = expected_home_pose(center, span)
    orbit_away(page)
    orbitted = settled_cam(page)
    off = angle_deg(cam_dir(orbitted), cam_dir(exp_boot))
    assert off > 20.0, f"the orbit moved only {off:.1f} deg off home"
    click_reset(page)
    homed = settled_cam(page)
    assert near(homed[:3], exp_cam, 1.0), f"{homed} vs {exp_cam}"
    assert near(homed[3:], exp_target, 1.0), f"{homed} vs {exp_target}"
    offsets = json.loads(fetch(base_url + "/api/parts/top/explode-offset"))[
        "explode_offset"
    ]
    st = page.evaluate(STATE)
    assert st["activeView"] == "Exploded", str(st)
    assert st["progress"] == 1, str(st)
    assert near(st["meshPos"]["top"], offsets, 0.01), str(st["meshPos"]["top"])


def test_reset_in_part_homes_onto_the_solo_part(page, base_url):
    click_view(page, "Assembly")
    page.wait_for_function(f"{CANVAS}.explodeProgress === 0", timeout=10000)
    click_view(page, "Part")
    page.wait_for_function(SOLO_READY, timeout=30000)
    page.wait_for_timeout(150)
    side_min, side_max = stl_bbox(fetch(base_url + "/api/parts/side-left/mesh?step=12"))
    center, span = bbox_center_span(side_min, side_max)
    part_cam, part_target, _ = expected_home_pose(center, span)
    part_entry = settled_cam(page)
    orbit_away(page)
    orbitted = settled_cam(page)
    off = angle_deg(cam_dir(orbitted), cam_dir(part_entry))
    assert off > 20.0, f"the orbit moved only {off:.1f} deg off the part"
    click_reset(page)
    homed = settled_cam(page)
    assert near(homed[:3], part_cam, 1.0), f"{homed} vs {part_cam}"
    assert near(homed[3:], part_target, 1.0), f"{homed} vs {part_target}"
