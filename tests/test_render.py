"""The README picture: its camera pinned, its bytes pinned.

woodkit.render's HOME is the pose viewer/viewer.html boots and Resets
to; shelf/render.py places assembly.png's camera through it. The pose
is spelled twice — the page's HOME_POSITION and the kit's HOME —
because the page cannot
import Python and the render cannot execute JavaScript; the coupling
test is the mechanical link between them: parse the page's constant,
import the render's, require them equal. A pose round that edits one
file and forgets the other fails here instead of shipping a README
picture that shows the wrong face.

The committed PNG is also a regeneration pin, like the SVG sheets:
rendering the assembly must reproduce the committed bytes. Rendering
runs headless chromium, which the suite otherwise never needs, so the
pin skips where the browser is absent — a skip means "no browser",
never a silently unverified picture, and CI installs chromium, so the
pin runs on every push and PR.
"""

import re
from pathlib import Path

import pytest
from playwright import sync_api

from shelf import render
from woodkit.render import HOME


def _viewer_home() -> tuple[float, ...]:
    """HOME_POSITION as the page itself spells it, parsed from source."""
    page = Path(render.__file__).resolve().parents[1] / "viewer" / "viewer.html"
    match = re.search(r"HOME_POSITION = new THREE\.Vector3\(([^)]*)\)", page.read_text())
    assert match, "viewer.html no longer spells HOME_POSITION"
    return tuple(float(v) for v in match.group(1).split(","))


def test_the_boot_pose_is_one_constant():
    """The kit's HOME and the viewer's HOME_POSITION are the same
    numbers: the README picture, the served boot, and Reset all show
    the same face."""
    assert HOME == _viewer_home()


# --- the assembly.png byte pin ---


def _chromium_executable() -> Path | None:
    """The playwright chromium binary, or None when not installed."""
    with sync_api.sync_playwright() as p:
        path = Path(p.chromium.executable_path)
    return path if path.exists() else None


@pytest.mark.skipif(
    _chromium_executable() is None,
    reason="headless chromium is not installed — "
    "`uv run python -m playwright install chromium` once; "
    "CI installs it, so the pin runs on every push and PR",
)
def test_render_reproduces_the_committed_png(tmp_path):
    """assembly.png is what shelf.render produces: regenerate to a temp
    path and require the committed bytes — the renderer is deterministic
    under the software GL, so any difference is drift, never noise."""
    fresh = render.render(tmp_path / "assembly.png")
    assert fresh.read_bytes() == render.OUT.read_bytes(), (
        "assembly.png differs from a fresh render — run make render and "
        "commit the result (or find the drift)"
    )
