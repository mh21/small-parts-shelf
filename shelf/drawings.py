"""True-scale SVG shop drawings of the boards.

Four sheets: the side board's inner (routed) and rear faces, the deck
board, and the back pane. Each sheet is the projected line-work of the
actual 3D part — the projection cannot disagree with the model — plus
parametric dimension annotations with labels derived from the
parameters, so a drawing cannot lie. The Sheet machinery, the drafting
style, and the font pin live in woodkit.drafting; the number labels
share the kit's formatter with the echo.

The side board's inner face is drawn as a face map (back edge left):
the viewer's projection of that face has the back edge right, so the
sheet mirrors it. The rear, deck, and pane sheets match their viewer
projections directly.

The test suite pins the sheets against the committed files by element
set (tests/test_drawings.py) — regenerating must reproduce them.

Usage: python -m shelf.drawings  (writes drawings/*.svg at the repo root)
"""

from pathlib import Path

from woodkit.drafting import Sheet
from woodkit.numbers import fmt

from shelf import model as m
from shelf import steps as ms

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "drawings"


# --- the sheets ---


def side_drawing(p, d):
    """The side board's inner (routed) face as a face map: X across the
    board depth (back edge at 0), Z up."""
    board = ms.side_board_steps(p, d).final
    sh = Sheet(board, (-1, 0, 0), (0, 0, 1), mirror=True)
    depth, height = d.depth, d.side_h
    dowel_y = [f * d.depth for f in p.dowel_yf]
    screw_y = [f * d.depth for f in p.screw_yf]

    for k in range(p.rows):
        zc = d.cheek_1 + k * d.pitch
        sh.centerline((-2, zc + d.slit_h / 2), (depth + 8, zc + d.slit_h / 2))
    sh.centerline((d.notch_width / 2, d.rebate_bottom),
                  (d.notch_width / 2, d.side_h - 6))
    sh.xmark((d.notch_width / 2, d.keyhole_z))
    for zy in (p.wood / 2, d.side_h - p.wood / 2):
        for yy in dowel_y + screw_y:
            sh.xmark((yy, zy))

    if p.show_dims:
        sh.dim((0, 0), (depth, 0), (0, -30), fmt(depth))
        sh.dim((0, 0), (0, height), (-28, 0), fmt(height))
        sh.dim((0, 0), (0, d.cheek_1), (-52, 0), fmt(d.cheek_1))
        sh.dim((0, 0), (0, d.rebate_bottom), (-76, 0), fmt(d.rebate_bottom))
        sh.dim((depth, d.cheek_1 + d.slit_h / 2),
               (depth, d.cheek_1 + d.slit_h / 2 + d.pitch), (30, 0), fmt(d.pitch))
        sh.dim((depth, d.cheek_1), (depth, d.cheek_1 + d.slit_h), (54, 0),
               fmt(d.slit_h))
        sh.dim((depth, d.keyhole_z), (depth, d.side_h), (30, 0),
               fmt(d.side_h - d.keyhole_z))
        sh.dim((depth, d.side_h - p.wood / 2), (depth, d.side_h), (54, 0),
               fmt(p.wood / 2))
        sh.dim((0, 0), (d.notch_width, 0), (0, -12), fmt(d.notch_width))
        sh.dim((0, 0), (screw_y[0], 0), (0, -54), fmt(screw_y[0]))
        sh.dim((0, 0), (dowel_y[0], 0), (0, -78), fmt(dowel_y[0]))
        sh.dim((0, 0), (dowel_y[1], 0), (0, -102), fmt(dowel_y[1]))
        sh.dim((0, 0), (screw_y[1], 0), (0, -126), fmt(screw_y[1]))
        sh.dia_callout((dowel_y[1], d.side_h - p.wood / 2), p.dowel_d,
                       f"ø{fmt(p.dowel_d)} × {fmt(p.dowel_depth_side)}", 135)
        sh.dia_callout((screw_y[0], d.side_h - p.wood / 2), p.screw_d,
                       f"ø{fmt(p.screw_d)} csk", 45)

    sh.title([
        "side board - inner face (1:1)",
        "Z from the bottom edge · Y from the back edge · rows pitched from the first cheek",
        "the two boards are a mirrored pair: board 2 is this pattern routed",
        "end-for-end - every height measured from the TOP edge (the same",
        "numbers from the opposite edge; the rebate runs to the bottom edge,",
        "open there) - flipped belly-over at install, routed face in, back",
        "edge back - mark after routing: this sheet as drawn = board R,",
        "the end-for-end board = board L",
    ])
    return sh


def side_rear_drawing(p, d):
    """The side board's rear band (rebate, plate pilots): X across the
    stock thickness (inner face at 0), Z up. Wood operations only — the
    plate is purchased hardware, so the sheet projects the board alone;
    its install story (mark the echoed keyhole height) lives in
    BUILD.md. The pilots dimension from the wood's own datums: heights
    from the board's edges, the pair on the stock's thickness
    centerline, straddling the top slit's opening."""
    board = ms.side_board_steps(p, d).final  # the wood board, no plate
    sh = Sheet(board, (0, -1, 0), (0, 0, 1))
    psmid = d.plate_bottom + p.plate_len / 2
    dz = p.plate_screw_spacing / 2

    for off in (dz, -dz):
        sh.xmark((p.wood / 2, psmid + off))

    if p.show_dims:
        sh.dim((0, 0), (p.wood, 0), (0, -30), fmt(p.wood))
        sh.dim((0, 0), (p.notch_depth, 0), (0, -54), fmt(p.notch_depth))
        sh.dim((0, 0), (p.wood / 2, 0), (0, -78), fmt(p.wood / 2))
        sh.dim((0, 0), (0, d.side_h), (-28, 0), fmt(d.side_h))
        sh.dim((0, 0), (0, psmid - dz), (-52, 0), fmt(psmid - dz))
        sh.dim((0, 0), (0, d.rebate_bottom), (-76, 0), fmt(d.rebate_bottom))
        sh.dim((p.wood, psmid - dz), (p.wood, psmid + dz), (30, 0),
               fmt(p.plate_screw_spacing))
        sh.dim((p.wood, psmid + dz), (p.wood, d.side_h), (54, 0),
               fmt(d.side_h - psmid - dz))
        sh.dia_callout((p.wood / 2, psmid - dz), p.plate_screw_pilot_d,
                       f"ø{fmt(p.plate_screw_pilot_d)} × {fmt(p.plate_pilot_depth)}",
                       -60, 20)

    sh.title([
        "side board - rear face (1:1)",
        "Z from the bottom edge · X from the inner face",
    ])
    return sh


def deck_drawing(p, d):
    """The deck board's inner face (bottom = top, one drawing serves
    both): X across the width, Y the depth (back edge at 0)."""
    board = ms.deck_board_steps(p, d).final
    sh = Sheet(board, (0, 0, 1), (0, 1, 0))
    dowel_y = [f * d.depth for f in p.dowel_yf]
    screw_y = [f * d.depth for f in p.screw_yf]

    for yy in dowel_y + screw_y:
        sh.centerline((-40, yy), (-2, yy))
        sh.centerline((d.inner_w + 2, yy), (d.inner_w + 40, yy))
        sh.xmark((0, yy))
        sh.xmark((d.inner_w, yy))

    if p.show_dims:
        sh.dim((0, 0), (d.inner_w, 0), (0, -30), fmt(d.inner_w))
        sh.dim((d.inner_w, 0), (d.inner_w, d.depth), (30, 0), fmt(d.depth))
        sh.dim((0, 0), (0, d.notch_width), (-30, 0), fmt(d.notch_width))
        sh.dim((0, 0), (0, dowel_y[0]), (-54, 0), fmt(dowel_y[0]))
        sh.dim((0, 0), (0, dowel_y[1]), (-78, 0), fmt(dowel_y[1]))
        sh.leader((0, dowel_y[0]), f"ø{fmt(p.dowel_d)} × {fmt(p.dowel_depth_deck)}", 135)
        sh.leader((0, screw_y[0]), f"ø{fmt(p.screw_pilot_d)} × {fmt(p.screw_pilot_depth)}",
                  70)

    sh.title([
        "deck board - inner face (bottom = top, 1:1)",
        "Y from the back edge · both ends identical",
    ])
    return sh


def pane_drawing(p, d):
    """The back pane's front face: X the width, Y up from the bottom
    edge."""
    pane = ms.back_pane_steps(p, d).final
    sh = Sheet(pane, (0, 0, 1), (0, 1, 0))
    lower_w = d.inner_w + 2 * (p.notch_depth - p.pane_side_clear)
    total_h = d.pane_top - d.pane_bottom
    step_y = d.pane_step - d.pane_bottom

    if p.show_dims:
        sh.dim((0, 0), (lower_w, 0), (0, -30), fmt(lower_w))
        sh.dim((lower_w, 0), (lower_w, total_h), (30, 0), fmt(total_h))
        sh.dim((lower_w, 0), (lower_w, step_y), (54, 0), fmt(step_y))
        sh.dim((p.notch_depth, total_h), (lower_w - p.notch_depth, total_h),
               (0, 30), fmt(lower_w - 2 * p.notch_depth))
        sh.dim((lower_w - p.notch_depth, step_y), (lower_w, step_y), (0, 12),
               fmt(p.notch_depth))

    sh.title([
        f"{fmt(p.pane_t)} mm HDF - front face (1:1)",
        "heights from the bottom edge · widths overall",
    ])
    return sh


SHEETS = {
    "side": side_drawing,
    "side-rear": side_rear_drawing,
    "deck": deck_drawing,
    "pane": pane_drawing,
}


def build_all():
    """Build every sheet; returns {name: Sheet}."""
    p, d = m.checked(m.Params())
    return {name: build(p, d) for name, build in SHEETS.items()}


def main():
    OUT.mkdir(exist_ok=True)
    for name, sheet in build_all().items():
        path = OUT / f"{name}.svg"
        sheet.write(path)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
