"""The lighting rig's guard: the CAD headlight must not blow out. The
model is screenshotted head-on from both sides (front +Y / back -Y) at
the fit distance: zero pure-white pixels on either face — the three.js
physical-units math keeps combined irradiance below clip — while the
render still carries a real color spread (hundreds of distinct colors,
the shaded gradient the blowout would flatten).
"""

from harness import blowout, click_fit


def test_no_blowout_and_a_real_color_spread_head_on(page, shots):
    click_fit(page)
    page.wait_for_timeout(300)
    front_white, front_colors, front_png = blowout(page, shots, "blowout-front", +1)
    back_white, back_colors, back_png = blowout(page, shots, "blowout-back", -1)
    assert front_white == 0 and back_white == 0, (
        f"pure-white pixels — front {front_white} ({front_png}), "
        f"back {back_white} ({back_png})"
    )
    assert min(front_colors, back_colors) > 100, (
        f"color spread too flat — front {front_colors}, back {back_colors}"
    )
