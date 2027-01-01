"""The drafting conventions: one true-scale sheet, its annotation
layers, its export.

Sheet projects a part's line-work at true scale in millimetres — the
projection cannot disagree with the part — shifts it so the part's
lower-left corner lands at the origin in sheet coordinates, and
collects the annotation layers: ExtensionLine dims with labels,
hand-built leader callouts taking the native Arrow for the head
(the one hand-built annotation the API leaves to you), centerlines,
x-marks, and note lines. write() exports through build123d's ExportSVG
with the layer conventions (Part / Center / Dims), then injects a
pure-white background rect covering the viewBox as the svg root's
first child — ExportSVG emits no background, and a transparent sheet
renders as black line-work illegible on the viewer's dark backdrop
and inconsistent in print.

The body font is pinned to the file fontconfig resolves "Arial" to:
glyph outlines bake into the SVG at export, so the resolved FILE is
what the committed sheets' element-set pins depend on — fontconfig
substitutes "Arial" per host (Liberation Sans on a stock Linux; install
fonts-liberation where it is missing).

The sheets are pageless true-scale outlines in millimetres (tileable
across sheets), not TechnicalDrawing pages: a 1:1 half-metre-tall board
fits no standard page. Export at 100% — never fit-to-page — and lay the
routed board on the printout to verify feature positions. The
background rect copies the viewBox's own numbers and touches no other
attribute, so the 1:1 print property survives it.
"""

import math
import re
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

# the resolved body font, pinned so the callout glyphs cannot silently
# vary between machines (fontconfig substitutes "Arial" per host; the
# resolved file is the principled pin)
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


def _add_white_background(path):
    """Inject a white rect covering the viewBox as the svg root's first
    child: the viewer's dark backdrop and print both need the sheet to
    carry its own background. The rect copies the viewBox's own tokens,
    so it covers it exactly; as the first child it paints behind every
    layer of ink, and no other attribute is touched, so the 1:1 print
    property stands."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    root = re.search(r"<svg\b[^>]*>", text)
    box = re.search(r'viewBox="([^"]+)"', root.group(0)) if root else None
    if box is None:
        raise ValueError(
            f"{path}: the exported svg carries no root viewBox — "
            "cannot inject the white background"
        )
    x, y, w, h = box.group(1).split()
    rect = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff"/>'
    path.write_text(text[:root.end()] + "\n  " + rect + text[root.end():],
                    encoding="utf-8")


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
        _add_white_background(path)


DRAFT = Drafting(font_size=10, arrow_length=4, line_width=0.35,
                 display_units=False, decimal_precision=0)
