"""The boot-pose render plumbing: a committed PNG at the viewer's boot
camera.

build123d has no native image export; tcv_screenshots renders a shape
in a headless chromium (three-cad-viewer), deterministic across runs
under the software GL (SwiftShader).

HOME is the boot pose the viewer homes its camera along — the same
constant the viewer page spells as its HOME_POSITION, pinned equal by
the render-coupling test — from the content's bounding-box center: a
front three-quarter view of the open face. The projection is the
renderer's orthographic default at zoom 1, the framing every tcv view
shares; the camera sits at tcv's camera_distance convention (5 x the
bounding radius) so the near/far planes behave like every other tcv
view.

A design's render spec (the shelf's is shelf/render.py) picks the
shape and the output path and calls render_png.
"""

import math
from pathlib import Path

import tcv_screenshots as tcv

# The boot placement, mirrored from the viewer page's HOME_POSITION (the
# camera placement against the default target at the origin — the front
# three-quarter view of the open face). The direction from the target
# is the pose; the length only needs to clear the model, because the
# orthographic framing comes from the zoom.
HOME = (900.0, 1300.0, 900.0)


def boot_position(center, radius) -> list[float]:
    """The camera position for the boot pose: HOME's direction from the
    content center, at tcv's camera_distance convention (5 × the
    bounding radius) so the near/far planes behave like every other
    tcv view."""
    n = math.sqrt(sum(v * v for v in HOME))
    return [c + v / n * 5 * radius for c, v in zip(center, HOME)]


def render_png(shape, out: Path) -> Path:
    """Render shape at the boot pose; returns the written path."""
    bb = shape.bounding_box()
    center = (bb.center().X, bb.center().Y, bb.center().Z)
    radius = max(
        (bb.min.X - center[0]) ** 2 + (bb.min.Y - center[1]) ** 2 + (bb.min.Z - center[2]) ** 2,
        (bb.max.X - center[0]) ** 2 + (bb.max.Y - center[1]) ** 2 + (bb.max.Z - center[2]) ** 2,
    ) ** 0.5
    # tcv's default lighting (ambient 1.0 + direct 1.1) blows
    # camera-facing faces out to near-white and hides the wood tone
    tcv.set_defaults(ambient_intensity=0.5, direct_intensity=0.75)
    tcv.screenshot(
        shape,
        name=out.stem,
        reset_camera=tcv.Camera.RESET,
        position=boot_position(center, radius),
        target=list(center),
    )
    result = tcv.render_models(tcv.get_screenshots(), out.parent, headless=True, gpu=False)
    failed = [Path(f).stem for f in result.failed]
    if failed:
        raise RuntimeError(f"renders failed: {failed}")
    return next(Path(f) for f in result.written if Path(f).name == out.name)
