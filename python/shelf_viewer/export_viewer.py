"""Per-part STL export for the live three.js viewer.

Writes build/viewer/ next to the repo root: one binary STL per named
assembly body — the same bodies assembly_parts places, with the hanger
plates split out of the side boards as their own parts so the viewer can
toggle them separately — plus manifest.json (parts in the sidebar's
reading order with explicit group and order fields, colors from the
model's own material assignments, default visibility, and each part's
explode offset derived from the model's own assembled and exploded
placements; plus the shop drawings make py-drawings has generated, so
the viewer's Drawings panel finds them), version.json (the counter the
viewer polls; bumped last, after every file it guards is in place), and
a copy of the viewer page (shelf_viewer/viewer.html) so the build
directory serves as-is from any static file server.

Usage: python -m shelf_viewer.export_viewer  (writes build/viewer/)
"""

import json
import shutil
from pathlib import Path

from build123d import Color, export_stl

import model as m
import model_steps as ms

REPO = Path(__file__).resolve().parents[2]  # python/shelf_viewer/ -> repo root
OUT = REPO / "build" / "viewer"
HTML = Path(__file__).resolve().parent / "viewer.html"  # the page ships in the package

# The sidebar's reading order: carcass boards (the two sides, the
# structural decks, the pane), then the hanger hardware, then the boxes
# by level. The manifest carries group + order per part; the viewer
# renders the groups as headers.
_GROUPS = ("Carcass", "Hardware", "Boxes")
_CARCASS_RANK = {"side-left": 0, "side-right": 1, "bottom": 2, "top": 3, "pane": 4}

# The shop-drawing sheets (make py-drawings writes renders/py-*.svg),
# keyed by the name the viewer's Drawings panel shows. Only sheets whose
# file exists are copied — run make py-drawings to (re)generate them.
DRAWINGS = {
    "side": "py-side-drawing.svg",
    "side-rear": "py-side-rear-drawing.svg",
    "deck": "py-deck-drawing.svg",
    "pane": "py-pane-drawing.svg",
}


def _sidebar_key(name: str) -> tuple[int, list]:
    """(group rank, sort key) placing each part in its sidebar group in
    a stable, natural order — box-10 sorts after box-2."""
    if name in _CARCASS_RANK:
        return 0, [_CARCASS_RANK[name]]
    if name.startswith("plate-"):
        return 1, [name]
    if name.startswith("box-"):
        return 2, [int(name.removeprefix("box-"))]
    raise ValueError(f"no sidebar group for part {name!r} — extend _sidebar_key")


def viewer_parts(p, d, finals=None) -> list[tuple[str, object, object]]:
    """The assembly's named bodies as (name, assembled leaf, exploded
    leaf) triples — the hanger plates split out of the side boards under
    their own names, each leaf paired with its exploded twin so the
    viewer can derive its explode offset from the model's own two
    placements. finals (keyed by step-model name) overrides the part
    solids — the server passes its already-driven sequences' finals so a
    rebuild builds every part exactly once."""
    exploded = ms.assembly_parts(
        m.with_overrides(p, exploded=True), d, finals
    )
    parts = []
    for (name, asm), (_, exp) in zip(ms.assembly_parts(p, d, finals), exploded):
        for a, e in zip(asm.children, exp.children):
            if a.color == Color("Silver"):
                parts.append((f"plate-{name.removeprefix('side-')}", a, e))
            else:
                parts.append((name, a, e))
    return parts


def _offset(asm, exp) -> list[float]:
    """The explode vector: the bbox-center shift from the assembled to
    the exploded position."""
    a, e = asm.bounding_box().center(), exp.bounding_box().center()
    return [e.X - a.X, e.Y - a.Y, e.Z - a.Z]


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


def _export_drawings(out_dir: Path, renders_dir: Path = REPO / "renders") -> list[dict]:
    """Copy the generated shop drawings into the build; returns the
    manifest's drawing entries. Sheets that haven't been generated are
    skipped rather than failed — make py-drawings creates them."""
    drawings = []
    for name, filename in DRAWINGS.items():
        src = renders_dir / filename
        if not src.exists():
            continue
        file = f"drawings/{name}.svg"
        (out_dir / file).parent.mkdir(parents=True, exist_ok=True)
        _atomic(out_dir / file, lambda t: shutil.copy(src, t))
        drawings.append({"name": name, "file": file})
    return drawings


def export(parts, out_dir=OUT) -> tuple[dict, int]:
    """Write the STLs, the manifest and the version bump; returns the
    manifest dict and the new version."""
    (out_dir / "parts").mkdir(parents=True, exist_ok=True)
    parts = sorted(parts, key=lambda t: _sidebar_key(t[0]))
    manifest = {"parts": [], "drawings": _export_drawings(out_dir)}
    for order, (name, asm, exp) in enumerate(parts):
        file = f"parts/{name}.stl"
        _atomic(out_dir / file, lambda t: export_stl(asm, t))
        manifest["parts"].append(
            {
                "name": name,
                "file": file,
                "color": _hex(asm.color),
                "visible": True,
                "explode_offset": _offset(asm, exp),
                "group": _GROUPS[_sidebar_key(name)[0]],
                "order": order,
            }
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
