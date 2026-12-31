"""The boot pose: one constant, two spellings.

shelf/render.py places the README's assembly.png camera at the pose
viewer/viewer.html boots and Resets to. The pose is spelled twice — the
page's HOME_POSITION and the render's HOME — because the page cannot
import Python and the render cannot execute JavaScript; this suite is
the mechanical link between them: parse the page's constant, import the
render's, require them equal. A pose round that edits one file and
forgets the other fails here instead of shipping a README picture that
shows the wrong face.
"""

import re
from pathlib import Path

from shelf import render


def _viewer_home() -> tuple[float, ...]:
    """HOME_POSITION as the page itself spells it, parsed from source."""
    page = Path(render.__file__).resolve().parents[1] / "viewer" / "viewer.html"
    match = re.search(r"HOME_POSITION = new THREE\.Vector3\(([^)]*)\)", page.read_text())
    assert match, "viewer.html no longer spells HOME_POSITION"
    return tuple(float(v) for v in match.group(1).split(","))


def test_the_boot_pose_is_one_constant():
    """The render's HOME and the viewer's HOME_POSITION are the same
    numbers: the README picture, the served boot, and Reset all show
    the same face."""
    assert render.HOME == _viewer_home()
