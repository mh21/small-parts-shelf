"""The README render: the assembled shelf as one PNG, written to
assembly.png at the repo root.

build123d has no native image export; tcv_screenshots renders the model
in a headless chromium (three-cad-viewer). The renderer is deterministic
across runs with the software GL (SwiftShader), byte-identical on this
machine.

The camera sits at the viewer's boot pose: viewer.html homes the camera
along HOME_POSITION = (900, 1300, 900) from the content's bounding-box
center — a front three-quarter view of the open face, the slits with
their boxes — so this render places itself along the same direction at
the same target: the README picture matches what `make serve` boots to
and what its Reset view returns to. The projection is the renderer's
orthographic default at zoom 1, the framing every tcv view shares.

Usage: python -m shelf.render  (writes assembly.png at the repo root)
"""

import math
from pathlib import Path

import tcv_screenshots as tcv

from shelf import model as m
from shelf import steps as ms

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assembly.png"

# The boot placement, mirrored from viewer.html's HOME_POSITION (the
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


def render(out: Path = OUT) -> Path:
    """Render the assembly at the boot pose; returns the written path."""
    p, d = m.checked(m.Params())
    shape = ms.assembly_view(p, d)
    bb = shape.bounding_box()
    center = (bb.center().X, bb.center().Y, bb.center().Z)
    radius = max(
        (bb.min.X - center[0]) ** 2 + (bb.min.Y - center[1]) ** 2 + (bb.min.Z - center[2]) ** 2,
        (bb.max.X - center[0]) ** 2 + (bb.max.Y - center[1]) ** 2 + (bb.max.Z - center[2]) ** 2,
    ) ** 0.5
    # moderated studio lighting: the defaults (ambient 1.0 + direct 1.1)
    # blow camera-facing faces out to near-white and hide the wood tone
    tcv.set_defaults(ambient_intensity=0.5, direct_intensity=0.75)
    tcv.screenshot(
        shape,
        name="assembly",
        reset_camera=tcv.Camera.RESET,
        position=boot_position(center, radius),
        target=list(center),
    )
    result = tcv.render_models(tcv.get_screenshots(), out.parent, headless=True, gpu=False)
    failed = [Path(f).stem for f in result.failed]
    if failed:
        raise RuntimeError(f"renders failed: {failed}")
    return next(Path(f) for f in result.written if Path(f).name == out.name)


def main() -> None:
    path = render()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
