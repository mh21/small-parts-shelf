"""The README render: the assembled shelf as one PNG, written to
assembly.png at the repo root.

The camera sits at the viewer's boot pose — woodkit.render.HOME, the
front three-quarter view of the open face, the slits with their boxes
— so this render places itself along the same direction at the same
target: the README picture matches what `make serve` boots to and what
its Reset view returns to. woodkit.render holds the pose and the
deterministic tcv plumbing.

Usage: python -m shelf.render  (writes assembly.png at the repo root)
"""

from pathlib import Path

from woodkit.render import render_png

from shelf import model as m
from shelf import steps as ms

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assembly.png"


def render(out: Path = OUT) -> Path:
    """Render the assembly at the boot pose; returns the written path."""
    p, d = m.checked(m.Params())
    return render_png(ms.assembly_view(p, d), out)


def main() -> None:
    path = render()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
