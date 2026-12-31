"""PNG renders of the model's key views, via tcv_screenshots.

build123d has no native image export; tcv_screenshots renders the model
in a headless chromium (three-cad-viewer) and writes one PNG per
screenshot request. The renderer is deterministic across runs with the
software GL (SwiftShader), byte-identical on this machine.

The views mirror the committed OpenSCAD render set: the unfolded net
(read from above), the per-part technical views (the side board from its
routed inner face and from the rebate band, both decks, the pane), and
the assembly assembled and exploded. The named orthographic views
(iso/front/left/...) auto-fit the model, so the camera eye points differ
from the OpenSCAD cameras' — the geometry is the same, and the
dimension-echo parity test is the cross-implementation proof.

Usage: python render.py  (writes renders/py-*.png next to the repo root)
"""

from pathlib import Path

import tcv_screenshots as tcv
from build123d import Compound

import model as m
import model_steps as ms

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "renders"

# (png name, view builder, tcv named view)
# tcv's named views look along the +Z-up FreeCAD convention: "front" is
# the camera at -Y, "rear" at +Y. The side board's rear band (rebate,
# plate) faces -Y, so the back sheet uses FRONT — the camera at -Y.
VIEWS = [
    ("py-all", lambda p, d: ms.net_view(p, d), tcv.Camera.TOP),
    ("py-side", lambda p, d: ms.side_board(p, d), tcv.Camera.ISO),
    ("py-side-inner", lambda p, d: ms.side_board(p, d), tcv.Camera.LEFT),
    ("py-side-back", lambda p, d: ms.side_board(p, d), tcv.Camera.FRONT),
    ("py-bottom", lambda p, d: ms.deck_board(p, d), tcv.Camera.ISO),
    ("py-top", lambda p, d: ms.deck_board(p, d, is_top=True), tcv.Camera.ISO),
    ("py-pane", lambda p, d: ms.back_pane_steps(p, d).final, tcv.Camera.ISO),
    ("py-assembly", lambda p, d: ms.assembly_view(p, d), tcv.Camera.ISO),
    (
        "py-assembly-exploded",
        lambda p, d: ms.assembly_view(m.with_overrides(p, exploded=True), d),
        tcv.Camera.ISO,
    ),
]


def render(views=VIEWS, out_dir=OUT) -> list[Path]:
    """Render the given views to out_dir; returns the written paths."""
    p, d = m.checked(m.Params())
    # moderated studio lighting: the defaults (ambient 1.0 + direct 1.1)
    # blow camera-facing faces out to near-white and hide the wood tone
    tcv.set_defaults(ambient_intensity=0.5, direct_intensity=0.75)
    for name, build, camera in views:
        shape = build(p, d)
        tcv.screenshot(shape, name=name, reset_camera=camera)
    result = tcv.render_models(tcv.get_screenshots(), out_dir, headless=True, gpu=False)
    failed = [Path(f).stem for f in result.failed]
    if failed:
        raise RuntimeError(f"renders failed: {failed}")
    return list(result.written)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    written = render()
    for path in written:
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
