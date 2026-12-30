"""Per-part STL export for the live three.js viewer.

Writes build/viewer/ next to the repo root: one binary STL per named
assembly body — the same bodies assembly_parts places, with the hanger
plates split out of the side boards as their own parts so the viewer can
toggle them separately — plus manifest.json (part names, files, colors
from the model's own material assignments, and default visibility),
version.json (the counter the viewer polls; bumped last, after every
file it guards is in place), and a copy of viewer/viewer.html so the
build directory serves as-is from any static file server.

Usage: python export_viewer.py  (writes build/viewer/)
"""

import json
import shutil
from pathlib import Path

from build123d import Color, export_stl

import model as m

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "build" / "viewer"
HTML = REPO / "viewer" / "viewer.html"


def viewer_parts(p, d) -> list[tuple[str, object]]:
    """The assembly's named bodies as (name, leaf solid) pairs, the
    hanger plates split out of the side boards under their own names."""
    parts = []
    for name, shape in m.assembly_parts(p, d):
        for leaf in shape.children:
            if leaf.color == Color("Silver"):
                parts.append((f"plate-{name.removeprefix('side-')}", leaf))
            else:
                parts.append((name, leaf))
    return parts


def _hex(color) -> str:
    """The leaf's material as a CSS hex color — the model's palette."""
    if color is None:
        return "#808080"
    r, g, b = tuple(color)[:3]
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


def _atomic(path: Path, write) -> None:
    """write to a temp sibling, then replace path — the viewer's poll
    never reads a half-written file."""
    tmp = path.with_name(path.name + ".tmp")
    write(tmp)
    tmp.replace(path)


def _bump_version(out_dir: Path) -> int:
    """The reload counter: one past whatever the viewer last saw."""
    path = out_dir / "version.json"
    try:
        version = json.loads(path.read_text())["version"] + 1
    except (OSError, ValueError, KeyError):
        version = 1
    _atomic(path, lambda t: t.write_text(json.dumps({"version": version})))
    return version


def export(parts, out_dir=OUT) -> tuple[dict, int]:
    """Write the STLs, the manifest and the version bump; returns the
    manifest dict and the new version."""
    (out_dir / "parts").mkdir(parents=True, exist_ok=True)
    manifest = {"parts": []}
    for name, leaf in parts:
        file = f"parts/{name}.stl"
        _atomic(out_dir / file, lambda t: export_stl(leaf, t))
        manifest["parts"].append(
            {"name": name, "file": file, "color": _hex(leaf.color), "visible": True}
        )
    _atomic(
        out_dir / "manifest.json",
        lambda t: t.write_text(json.dumps(manifest, indent=2)),
    )
    shutil.copy(HTML, out_dir / "viewer.html")
    return manifest, _bump_version(out_dir)


def main() -> None:
    p, d = m.checked(m.Params())
    manifest, version = export(viewer_parts(p, d))
    print(f"wrote {OUT} (version {version}, {len(manifest['parts'])} parts)")


if __name__ == "__main__":
    main()
