"""The Drawings view: a pure panel swap — the canvas hides, the bare
sheet loads, and the sidebar's section carries exactly the four sheet
radios (no 3D controls). One scripted session, the tests in
definition order.

The module starts with an instance checkbox flipped and the camera
recorded, so the return from Drawings proves both survive the detour;
the last test re-enters the Part view (box type, step 0) before its
own detour, proving the part view's state survives Drawings too.
"""

import pytest

from harness import (
    SOLO_READY,
    STATE,
    click_sheet,
    click_view,
    drawings_state,
    near,
    post_reload,
    select_type,
    set_step,
    toggle_part,
    wait_version,
)


@pytest.fixture(autouse=True, scope="module")
def cam_before(page, booted):
    """The Assembly camera with box-8 hidden — the baseline the return
    from Drawings must restore."""
    toggle_part(page, "box-8")
    return page.evaluate(STATE)["cam"]


def test_drawings_swaps_the_panel(page, cam_before):
    click_view(page, "Drawings")
    page.wait_for_timeout(400)
    st = page.evaluate(STATE)
    dwg = drawings_state(page)
    assert dwg["canvasHidden"], str(dwg)
    assert not dwg["panelHidden"], str(dwg)
    assert dwg["loaded"], str(dwg)
    assert dwg["panelChildren"] == ["img"], str(dwg)
    assert not dwg["hasTabs"], str(dwg)
    assert st["view"] == "drawings" and st["activeView"] == "Drawings", str(st)


def test_drawings_sidebar_carries_only_the_sheet_radios(page, cam_before):
    st = page.evaluate(STATE)
    dwg = drawings_state(page)
    assert st["sidebarChildren"] == ["h1", "viewsel", "sheets", "status"], str(st)
    assert dwg["sheetRadios"] == ["side", "side-rear", "deck", "pane"], str(dwg)
    assert dwg["inputCount"] == 4, str(dwg)
    assert dwg["checkedSheet"] == dwg["selected"], str(dwg)
    assert dwg["selectedLabel"] == dwg["selected"], str(dwg)
    assert not st["hasParts"], str(st)
    assert not st["hasFit"] and not st["hasReset"], str(st)
    assert not st["hasStepper"], str(st)
    assert not st["hasTypes"], str(st)
    assert st["checkboxes"] == 0, str(st)
    assert (st["statusText"] or "").strip() != "", str(st)


def test_sheet_radios_switch_the_selected_drawing(page, cam_before):
    dwg = drawings_state(page)
    first = dwg["selected"]
    click_sheet(page, 1)
    page.wait_for_timeout(300)
    dwg2 = drawings_state(page)
    assert dwg2["selected"] == dwg2["sheetRadios"][1], str(dwg2)
    assert dwg2["selected"] != first, str(dwg2)
    assert dwg2["checkedSheet"] == dwg2["sheetRadios"][1], str(dwg2)
    assert dwg2["selectedLabel"] == dwg2["sheetRadios"][1], str(dwg2)
    assert dwg2["loaded"], str(dwg2)
    assert dwg2["imgSrc"].startswith("/api/drawings/side-rear"), str(dwg2)


def test_reload_preserves_the_view_and_selected_drawing(page, base_url, cam_before):
    before = drawings_state(page)["selected"]
    version = page.evaluate(STATE)["version"]
    post_reload(base_url)
    wait_version(page, version + 1)
    page.wait_for_function(
        f"document.querySelector('shelf-viewer').status.includes("
        f"'version {version + 1}')",
        timeout=30000,
    )
    page.wait_for_timeout(300)
    st = page.evaluate(STATE)
    dwg = drawings_state(page)
    assert st["view"] == "drawings" and st["activeView"] == "Drawings", str(st)
    assert dwg["selected"] == before, str(dwg)
    assert dwg["checkedSheet"] == dwg["selected"], str(dwg)
    assert dwg["selectedLabel"] == dwg["selected"], str(dwg)
    assert dwg["loaded"], str(dwg)
    assert dwg["imgSrc"].endswith(f"v={version + 1}"), str(dwg)


def test_back_to_assembly_restores_checkboxes_and_camera(page, cam_before):
    click_view(page, "Assembly")
    page.wait_for_timeout(400)
    st = page.evaluate(STATE)
    assert st["view"] == "assembly" and st["activeView"] == "Assembly", str(st)
    assert "box-8" in st["hiddenNames"], str(st)
    assert near(cam_before, st["cam"], 0.01), f"{cam_before} -> {st['cam']}"


def test_part_drawings_part_detour_keeps_the_part_state(page, cam_before):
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
    page.wait_for_timeout(300)
    part_cam = page.evaluate(STATE)["cam"]
    click_view(page, "Drawings")
    page.wait_for_timeout(300)
    click_view(page, "Part")
    page.wait_for_function(SOLO_READY, timeout=30000)
    page.wait_for_timeout(300)
    st = page.evaluate(STATE)
    assert st["view"] == "part", str(st)
    assert st["selectedType"] == "box" and st["stepIndex"] == 0, str(st)
    assert st["soloMesh"] is not None and st["soloMesh"]["name"] == "solo-box", str(st)
    assert "1/2" in (st["steplabel"] or ""), str(st)
    assert "lower section formed" in (st["steplabel"] or ""), str(st)
    assert near(part_cam, st["cam"], 0.01), f"{part_cam} -> {st['cam']}"
