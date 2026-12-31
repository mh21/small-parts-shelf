"""The boot experience: what a fresh page shows before anyone touches
it — one scripted session, the tests in definition order.

The boot pose is a RECORDED baseline (settled from the fresh boot, the
target of every later reset comparison), and the boot screenshot is
read with the hue-bucket probe: the SteelBlue box faces dominate the
front-facing view while the BurlyWood pane stays hidden behind them —
the pose assert and the what-is-shown assert catch different failure
modes together.
"""

from harness import (
    HOME_DIR,
    STATE,
    angle_deg,
    cam_dir,
    hue_bucket_fractions,
    settled_cam,
)


def test_one_selector_with_four_views_assembly_active(page):
    st = page.evaluate(STATE)
    assert st["activeView"] == "Assembly", str(st)
    assert st["view"] == "assembly", str(st)
    assert st["viewButtons"] == ["Assembly", "Exploded", "Part", "Drawings"], str(st)
    assert not st["hasModesel"], str(st)


def test_sidebar_order(page):
    st = page.evaluate(STATE)
    assert st["sidebarChildren"] == [
        "h1", "viewsel", "parts", "button", "button", "status",
    ], str(st["sidebarChildren"])


def test_assembly_shows_the_fifteen_instances_grouped(page):
    st = page.evaluate(STATE)
    assert st["visibleCount"] == 15, str(st)
    assert st["groups"] == ["Carcass", "Hardware", "Boxes"], str(st)


def test_no_exploded_checkbox_the_view_replaced_it(page):
    st = page.evaluate(STATE)
    assert st["checkboxes"] == 15, str(st)


def test_solo_off_assembled_positions(page):
    st = page.evaluate(STATE)
    assert st["solo"] is None and st["soloMesh"] is None, str(st)
    assert st["progress"] == 0, str(st)
    assert all(v == [0, 0, 0] for v in st["meshPos"].values()), str(st)


def test_both_camera_buttons_in_the_assembly_section(page):
    st = page.evaluate(STATE)
    assert st["hasFit"] and st["hasReset"], str(st["sidebarChildren"])


def test_boot_camera_sits_at_the_home_orientation(page):
    boot_pose = settled_cam(page)
    off = angle_deg(cam_dir(boot_pose), HOME_DIR)
    assert off < 0.5, f"{off:.2f} deg off home"


def test_boot_shows_the_open_front(page, shots):
    page.wait_for_timeout(250)
    path = shots / "boot.png"
    page.locator("viewer-canvas").screenshot(path=path)
    blue, pane = hue_bucket_fractions(path)
    assert blue > 0.05, f"box faces only {100 * blue:.1f}% of {path}"
    assert pane < 0.01, f"pane covers {100 * pane:.1f}% of {path}"
