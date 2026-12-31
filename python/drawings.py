"""True-scale SVG shop drawings of the boards, via build123d's drawing API.

Four sheets mirroring the OpenSCAD shop-drawing set: the side board's
inner (routed) and rear faces, the deck board, and the back pane. Each
sheet is the projected line-work of the actual 3D part — the projection
cannot disagree with the model — plus parametric dimension annotations
(ExtensionLine with labels derived from the parameters, so a drawing
cannot lie), hand-built leader callouts with native Arrow heads at the
rim tips for the drilled features, and a conventions line stating the
sheet's datum frame.

The sheets are pageless true-scale outlines in millimetres (the same
1:1-print form as the OpenSCAD SVGs, tileable across sheets), not
TechnicalDrawing pages: a 1:1 half-metre-tall board fits no standard
page. Export at 100% — never fit-to-page — and lay the routed board on
the printout to verify feature positions.

The side board's inner face is drawn as a face map (back edge left,
matching the OpenSCAD sheet): the viewer's projection of that face has
the back edge right, so the sheet mirrors it. The rear, deck, and pane
sheets match their viewer projections directly.

Usage: python drawings.py  (writes renders/py-*-drawing.svg)
"""

import math
import subprocess
from pathlib import Path

from build123d import (
    Arrow,
    Compound,
    Drafting,
    Edge,
    ExportSVG,
    ExtensionLine,
    LineType,
    Mode,
    Plane,
    Pos,
    TextAlign,
    Text,
    Unit,
    Vector,
)

import model as m
import model_steps as ms

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "renders"

# the resolved body font, pinned so the callout glyphs cannot silently
# vary between machines (fontconfig substitutes "Arial" per host; the
# resolved file is the principled pin — the comparison's finding)
FONT_FILE = None
try:
    FONT_FILE = subprocess.run(
        ["fc-match", "--format", "%{file}", "Arial"],
        capture_output=True,
        text=True,
        timeout=10,
    ).stdout.strip() or None
except OSError:
    FONT_FILE = None


def _text(txt, size, at, align=(TextAlign.LEFT, TextAlign.BOTTOM)):
    t = Text(txt, size, font_path=FONT_FILE, text_align=align)
    return Pos(at[0], at[1], 0) * t


def _fmt(v):
    """Shortest-form label, matching OpenSCAD's str()."""
    return f"{v:.6g}"


class Sheet:
    """One drawing sheet: projected line-work plus annotation layers."""

    def __init__(self, part, view_dir, up, mirror=False):
        center = part.bounding_box().center()
        vis, _hid = part.drawing_view(
            center + Vector(*view_dir) * 1000, Vector(*up), look_at=center
        )
        edges = list(vis)
        if mirror:
            edges = [e.mirror(Plane.YZ) for e in edges]
        bb = Compound(children=edges).bounding_box()
        shift = Pos(-bb.min.X, -bb.min.Y, 0)
        # the part's lower-left corner lands at (0, 0) in sheet coordinates
        self.edges = [shift * e for e in edges]
        self.centerlines = []
        self.dims = []
        self.notes = []
        self.labels = []

    # --- annotation primitives ---

    def dim(self, p1, p2, offset, label):
        """A dimension with extension lines from the measured points."""
        self.dims.append(
            ExtensionLine([tuple(p1), tuple(p2)], offset=offset, draft=DRAFT,
                          label=label)
        )
        self.labels.append(label)

    def leader(self, start, label, ang_deg, length=14, shoulder=6):
        """A leader callout: an arrow from the feature's rim out to a
        short shoulder, the label riding past the tip — the one
        hand-built annotation the API leaves to you, taking build123d's
        native Arrow for the head (the shaft becomes its swept tip)."""
        ang = math.radians(ang_deg)
        elbow = (start[0] + length * math.cos(ang),
                 start[1] + length * math.sin(ang))
        sgn = 1 if math.cos(ang) >= 0 else -1
        tip = (elbow[0] + sgn * shoulder, elbow[1])
        self.dims.append(
            Arrow(
                DRAFT.arrow_length,
                Edge.make_line(Vector(*start, 0), Vector(*elbow, 0)),
                DRAFT.line_width,
                head_at_start=True,
                mode=Mode.PRIVATE,
            )
        )
        self.dims.append(
            Edge.make_line(Vector(*elbow, 0), Vector(*tip, 0))
        )
        self.notes.append(
            _text(label, 10, (tip[0] + sgn * 0.5, elbow[1] + 0.75),
                  align=(TextAlign.LEFT if sgn > 0 else TextAlign.RIGHT,
                         TextAlign.BOTTOM))
        )
        self.labels.append(label)

    def dia_callout(self, center, dia, label, ang_deg, length=14):
        """A leader leaving the feature's rim at ang_deg."""
        ang = math.radians(ang_deg)
        start = (center[0] + dia / 2 * math.cos(ang),
                 center[1] + dia / 2 * math.sin(ang))
        self.leader(start, label, ang_deg, length)

    def xmark(self, c, half=4):
        self.centerlines.append(
            Edge.make_line(Vector(c[0] - half, c[1], 0), Vector(c[0] + half, c[1], 0))
            + Edge.make_line(Vector(c[0], c[1] - half, 0), Vector(c[0], c[1] + half, 0))
        )

    def centerline(self, p1, p2):
        self.centerlines.append(
            Edge.make_line(Vector(*p1, 0), Vector(*p2, 0))
        )

    def title(self, lines):
        y = -160
        for line in lines:
            self.notes.append(_text(line, 10, (0, y)))
            y -= 15

    # --- export ---

    def write(self, path):
        exporter = ExportSVG(unit=Unit.MM, margin=5)
        exporter.add_layer("Part", line_weight=0.5)
        exporter.add_layer("Center", line_color="gray", line_weight=0.18,
                            line_type=LineType.DASHED)
        exporter.add_layer("Dims", line_color="black", line_weight=0.35)
        exporter.add_shape(self.edges, layer="Part")
        exporter.add_shape(self.centerlines, layer="Center")
        exporter.add_shape(self.dims, layer="Dims")
        exporter.add_shape(self.notes, layer="Dims")
        exporter.write(path)


def _unit():
    from build123d import Unit

    return Unit.MM


DRAFT = Drafting(font_size=10, arrow_length=4, line_width=0.35,
                 display_units=False, decimal_precision=0)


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
        sh.dim((0, 0), (depth, 0), (0, -30), _fmt(depth))
        sh.dim((0, 0), (0, height), (-28, 0), _fmt(height))
        sh.dim((0, 0), (0, d.cheek_1), (-52, 0), _fmt(d.cheek_1))
        sh.dim((0, 0), (0, d.rebate_bottom), (-76, 0), _fmt(d.rebate_bottom))
        sh.dim((depth, d.cheek_1 + d.slit_h / 2),
               (depth, d.cheek_1 + d.slit_h / 2 + d.pitch), (30, 0), _fmt(d.pitch))
        sh.dim((depth, d.cheek_1), (depth, d.cheek_1 + d.slit_h), (54, 0),
               _fmt(d.slit_h))
        sh.dim((depth, d.keyhole_z), (depth, d.side_h), (30, 0),
               _fmt(d.side_h - d.keyhole_z))
        sh.dim((depth, d.side_h - p.wood / 2), (depth, d.side_h), (54, 0),
               _fmt(p.wood / 2))
        sh.dim((0, 0), (d.notch_width, 0), (0, -12), _fmt(d.notch_width))
        sh.dim((0, 0), (screw_y[0], 0), (0, -54), _fmt(screw_y[0]))
        sh.dim((0, 0), (dowel_y[0], 0), (0, -78), _fmt(dowel_y[0]))
        sh.dim((0, 0), (dowel_y[1], 0), (0, -102), _fmt(dowel_y[1]))
        sh.dim((0, 0), (screw_y[1], 0), (0, -126), _fmt(screw_y[1]))
        sh.dia_callout((dowel_y[1], d.side_h - p.wood / 2), p.dowel_d,
                       f"ø{p.dowel_d:g} × {p.dowel_depth_side:g}", 135)
        sh.dia_callout((screw_y[0], d.side_h - p.wood / 2), p.screw_d,
                       f"ø{p.screw_d:g} csk", 45)

    sh.title([
        "side board - inner face (1:1)",
        "Z from the bottom edge · Y from the back edge · rows pitched from the first cheek",
    ])
    return sh


def side_rear_drawing(p, d):
    """The side board's rear band (rebate, plate, keyhole): X across the
    stock thickness (inner face at 0), Z up."""
    board = ms.side_board(p, d)  # with the plate installed
    sh = Sheet(board, (0, -1, 0), (0, 0, 1))
    psmid = d.plate_bottom + p.plate_len / 2
    dz = p.plate_screw_spacing / 2

    for off in (dz, -dz):
        sh.xmark((p.wood / 2, psmid + off))
    sh.xmark((p.wood / 2, d.keyhole_z))

    if p.show_dims:
        sh.dim((0, 0), (p.wood, 0), (0, -30), _fmt(p.wood))
        sh.dim((0, 0), (p.notch_depth, 0), (0, -54), _fmt(p.notch_depth))
        sh.dim((0, 0), (0, d.side_h), (-28, 0), _fmt(d.side_h))
        sh.dim((0, 0), (0, d.keyhole_z), (-52, 0), _fmt(d.keyhole_z))
        sh.dim((0, 0), (0, d.rebate_bottom), (-76, 0), _fmt(d.rebate_bottom))
        sh.dim((p.wood, psmid - dz), (p.wood, psmid + dz), (30, 0),
               _fmt(p.plate_screw_spacing))
        sh.dim((p.wood, d.plate_bottom), (p.wood, d.plate_bottom + p.plate_len),
               (54, 0), _fmt(p.plate_len))
        sh.dim((p.wood, d.keyhole_z), (p.wood, d.side_h), (78, 0),
               _fmt(d.side_h - d.keyhole_z))
        sh.dia_callout((p.wood / 2, psmid + dz), p.plate_screw_d,
                       f"ø{p.plate_screw_d:g}", -70, 10)
        sh.dia_callout((p.wood / 2, d.keyhole_z), p.keyhole_d,
                       f"ø{p.keyhole_d:g}", 250, 10)
        # the slot width, from the slot's left wall midpoint
        foot = d.keyhole_z + math.sqrt((p.keyhole_d / 2) ** 2
                                       - (p.keyhole_slot_w / 2) ** 2)
        tang = d.keyhole_z + d.keyhole_drop - p.keyhole_slot_w / 2
        sh.leader((p.wood / 2 - p.keyhole_slot_w / 2, (foot + tang) / 2),
                  _fmt(p.keyhole_slot_w), 135)
        sh.dia_callout((p.wood / 2, psmid - dz), p.plate_screw_pilot_d,
                       f"ø{p.plate_screw_pilot_d:g} × {p.plate_pilot_depth:g}",
                  -60, 20)
        sh.dia_callout((p.wood / 2, psmid - dz), p.csk_d, f"ø{p.csk_d:g}", -110, 20)

    sh.title([
        "side board - rear face (1:1)",
        "Z from the bottom edge · X from the inner face",
    ])
    return sh


def deck_drawing(p, d):
    """The deck board's inner face (bottom = top, one drawing serves
    both): X across the width, Y the depth (back edge at 0)."""
    board = ms.deck_board(p, d, is_top=False)
    sh = Sheet(board, (0, 0, 1), (0, 1, 0))
    dowel_y = [f * d.depth for f in p.dowel_yf]
    screw_y = [f * d.depth for f in p.screw_yf]

    for yy in dowel_y + screw_y:
        sh.centerline((-40, yy), (-2, yy))
        sh.centerline((d.inner_w + 2, yy), (d.inner_w + 40, yy))
        sh.xmark((0, yy))
        sh.xmark((d.inner_w, yy))

    if p.show_dims:
        sh.dim((0, 0), (d.inner_w, 0), (0, -30), _fmt(d.inner_w))
        sh.dim((d.inner_w, 0), (d.inner_w, d.depth), (30, 0), _fmt(d.depth))
        sh.dim((0, 0), (0, d.notch_width), (-30, 0), _fmt(d.notch_width))
        sh.dim((0, 0), (0, dowel_y[0]), (-54, 0), _fmt(dowel_y[0]))
        sh.dim((0, 0), (0, dowel_y[1]), (-78, 0), _fmt(dowel_y[1]))
        sh.leader((0, dowel_y[0]), f"ø{p.dowel_d:g} × {p.dowel_depth_deck:g}", 135)
        sh.leader((0, screw_y[0]), f"ø{p.screw_pilot_d:g} × {p.screw_pilot_depth:g}",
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
        sh.dim((0, 0), (lower_w, 0), (0, -30), _fmt(lower_w))
        sh.dim((lower_w, 0), (lower_w, total_h), (30, 0), _fmt(total_h))
        sh.dim((lower_w, 0), (lower_w, step_y), (54, 0), _fmt(step_y))
        sh.dim((p.notch_depth, total_h), (lower_w - p.notch_depth, total_h),
               (0, 30), _fmt(lower_w - 2 * p.notch_depth))
        sh.dim((lower_w - p.notch_depth, step_y), (lower_w, step_y), (0, 12),
               _fmt(p.notch_depth))

    sh.title([
        f"{p.pane_t:g} mm HDF - front face (1:1)",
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
        path = OUT / f"py-{name}-drawing.svg"
        sheet.write(path)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
