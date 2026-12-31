"""FastAPI construction server — serves the model on demand.

No files are written: the server builds the model in-process and streams
the tessellations; the viewer page (viewer/viewer.html, served at /) is
its only front end and boots straight against the API.

API surface:

    GET  /api/version                     the reload counter; recomputes
                                          the model-source stamp and
                                          rebuilds on change — the poll
                                          IS the file watcher
    GET  /api/parts                       the manifest: parts in the
                                          sidebar's reading order with
                                          group, color, explode offset,
                                          type and the part's
                                          construction steps (labels in
                                          build order), plus the Part
                                          view's type list (one entry
                                          per distinct construction)
    GET  /api/parts/{name}/mesh           the final part as binary STL,
                                          in its assembled position
    GET  /api/parts/{name}/mesh?step=N    the construction state at step
                                          N as binary STL, in the part's
                                          own frame (0 = raw stock,
                                          last = complete)
    GET  /api/parts/{name}/steps          the step list: step + label
    GET  /api/parts/{name}/explode-offset the explode vector (the model's
                                          own assembled-to-exploded shift)
    GET  /api/drawings/{sheet}            the SVG shop sheets
    POST /api/reload                      the manual force-rebuild: rebuild
                                          from the source modules and bump
                                          the version, no stamp gate

The step states are built eagerly per (re)load — the gateway
materializes every sequence in one drive — and each part's finished
solid is that sequence's final, shared with the assembly placements, so
a rebuild drives every part exactly once. The STL tessellations happen
lazily per request and cache in memory.

The version poll is the file watcher: /api/version stamps the imported
model sources (shelf/model.py, shelf/steps.py) with a content hash and,
when it changes, runs the reload path synchronously inside the poll —
re-import, rebuild, bump — so saving a model edit updates the open tab
within one poll cycle. A failed reload (a violated guard, a syntax error
mid-edit) keeps the previous build serving; the version stays untouched
and the next poll retries. POST /api/reload is the same rebuild without
the stamp gate — the manual force-rebuild, failing loudly.

Usage (make serve): uvicorn viewer.server:app --host 127.0.0.1 --port 8642
"""

import hashlib
import importlib
import tempfile
import threading
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from build123d import Color, export_stl
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

from shelf import model as m
from shelf import steps as ms

REPO = Path(__file__).resolve().parents[1]  # viewer/ -> repo root
HTML = Path(__file__).resolve().parent / "viewer.html"  # the page ships in the package


# --- the named assembly bodies and the sidebar's reading order ---


# The sidebar's reading order: carcass boards (the two sides, the
# structural decks, the pane), then the hanger hardware, then the boxes
# by level. The manifest carries group + order per part; the viewer
# renders the groups as headers.
_GROUPS = ("Carcass", "Hardware", "Boxes")
_CARCASS_RANK = {"side-left": 0, "side-right": 1, "bottom": 2, "top": 3, "pane": 4}

# The Part view's display names, keyed by the step-model name each
# instance's type field carries. A type the map doesn't know falls back
# to its key, so a new step model still lists instead of failing.
_TYPE_LABELS = {
    "side": "Side board",
    "deck": "Deck board",
    "pane": "Back pane",
    "plate": "Hanger plate",
    "box": "Box",
}


def type_entries(parts: list[dict], file_for) -> list[dict]:
    """The Part view's type list from the manifest's parts: one entry
    per distinct part type in the parts' order, the first instance of
    each type as its representative. file_for(type, rep) builds the
    entry's mesh URL — the representative's mesh endpoint, so the
    viewer's ?step=N fetches serve every construction state in the
    part's own frame."""
    reps: dict[str, dict] = {}
    for part in parts:
        reps.setdefault(part["type"], part)
    return [
        {
            "type": type_key,
            "label": _TYPE_LABELS.get(type_key, type_key),
            "file": file_for(type_key, rep),
        }
        for type_key, rep in reps.items()
    ]


# The shop-drawing sheets (make drawings writes drawings/*.svg), keyed by
# the name the viewer's Drawings view lists. Only sheets whose file
# exists are served — run make drawings to (re)generate them.
DRAWINGS = {
    "side": "side.svg",
    "side-rear": "side-rear.svg",
    "deck": "deck.svg",
    "pane": "pane.svg",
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
    solids — the store passes its already-driven sequences' finals so a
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


class Version(BaseModel):
    version: int


class Step(BaseModel):
    step: int
    label: str


class Part(BaseModel):
    name: str
    group: str
    order: int
    color: str
    visible: bool
    explode_offset: list[float]
    file: str
    step_model: str
    steps: list[Step]
    type: str


class TypeEntry(BaseModel):
    """One entry of the Part view's type list: a distinct construction
    (the STEP_MODELS registry's keys), its display label, and the mesh
    URL the part-type view fetches — the representative instance's mesh
    endpoint, so ?step=N serves every construction state."""

    type: str
    label: str
    file: str


class Drawing(BaseModel):
    name: str
    file: str


class Manifest(BaseModel):
    version: int
    parts: list[Part]
    types: list[TypeEntry]
    drawings: list[Drawing]


class ExplodeOffset(BaseModel):
    name: str
    explode_offset: list[float]


def _tessellate(shape) -> bytes:
    """The shape as binary STL bytes — export_stl writes files, so the
    tessellation round-trips through a temp file and caches in memory."""
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        export_stl(shape, f.name)
        f.seek(0)
        return f.read()


class Store:
    """One consistent build of the model: the checked parameters, the
    placed assembly parts, the construction step states, and the
    tessellation cache. Rebuilt whole on /api/reload; each request
    holds the reference it started with, so a rebuild never serves a
    mix of two builds."""

    def __init__(self, version: int):
        self.version = version
        self.p, self.d = m.checked(m.Params())
        # Every step sequence driven once (the gateway materializes each
        # in a single list()); the finals feed the assembly below, so a
        # rebuild builds every part exactly once.
        self.sequences = {
            key: ms.STEP_MODELS[key](self.p, self.d)
            for key in sorted(ms.STEP_MODELS)
        }
        finals = {key: seq.final for key, seq in self.sequences.items()}
        self.parts = viewer_parts(self.p, self.d, finals)  # (name, assembled, exploded)
        self._by_name = {name: (asm, exp) for name, asm, exp in self.parts}
        self._meshes: dict[tuple[str, int | None], bytes] = {}
        self._mesh_lock = threading.Lock()

    def steps_of(self, name: str) -> list[dict]:
        seq = self.sequences[ms.step_model(name)]
        return [{"step": i, "label": label} for i, label in enumerate(seq.labels)]

    def explode_offset(self, name: str) -> list[float]:
        asm, exp = self._by_name[name]
        return _offset(asm, exp)

    def mesh(self, name: str, step: int | None = None) -> bytes:
        """The part's STL: its assembled position (step None) or its
        construction state at step (the part's own frame)."""
        key = (name, step)
        with self._mesh_lock:
            cached = self._meshes.get(key)
        if cached is not None:
            return cached
        if step is None:
            shape = self._by_name[name][0]
        else:
            seq = self.sequences[ms.step_model(name)]
            if not 0 <= step < len(seq):
                raise IndexError(step)
            shape = seq.shapes[step]
        data = _tessellate(shape)
        with self._mesh_lock:
            return self._meshes.setdefault(key, data)

    def manifest(self) -> dict:
        parts = sorted(self.parts, key=lambda t: _sidebar_key(t[0]))
        out = []
        for order, (name, asm, _) in enumerate(parts):
            out.append(
                {
                    "name": name,
                    "group": _GROUPS[_sidebar_key(name)[0]],
                    "order": order,
                    "color": _hex(asm.color),
                    "visible": True,
                    "explode_offset": self.explode_offset(name),
                    "file": f"/api/parts/{name}/mesh",
                    "step_model": ms.step_model(name),
                    "steps": self.steps_of(name),
                    "type": ms.step_model(name),
                }
            )
        # The Part view's type list: the representative instance's mesh
        # endpoint per type, so the viewer's ?step=N fetches serve every
        # construction state of the part in its own frame.
        types = type_entries(out, lambda type_key, rep: rep["file"])
        return {
            "version": self.version,
            "parts": out,
            "types": types,
            "drawings": self._drawings(),
        }

    def _drawings(self) -> list[dict]:
        out = []
        for name, filename in DRAWINGS.items():
            if (REPO / "drawings" / filename).exists():
                out.append({"name": name, "file": f"/api/drawings/{name}"})
        return out


_store: Store | None = None
_store_lock = threading.Lock()
_stamp = ""  # the source stamp of the current build


def _source_stamp() -> str:
    """A cheap content hash of the imported model sources — the poll's
    change detector: two small reads and one sha256, far below the
    2-second poll budget."""
    h = hashlib.sha256()
    for mod in (m, ms):
        h.update(Path(mod.__file__).read_bytes())
    return h.hexdigest()


def _current_store() -> Store:
    """The current build; the first call builds it (version 1). The
    store lock must be held."""
    global _store, _stamp
    if _store is None:
        _store = Store(version=1)
        _stamp = _source_stamp()
    return _store


def get_store() -> Store:
    with _store_lock:
        return _current_store()


def ensure_current() -> Store:
    """The version poll's ensure-current guard: the poll is the file
    watcher. Recomputes the source stamp and, on change, runs the
    reload path synchronously under the store lock — re-import the
    model modules, rebuild the Store, bump the version. A failed
    rebuild (a syntax error mid-edit, a violated guard) keeps the
    previous build serving with the version untouched; the next poll
    retries. Every other endpoint serves the current Store unchanged."""
    global _store, _stamp
    with _store_lock:
        store = _current_store()
        stamp = _source_stamp()
        if stamp == _stamp:
            return store
        try:
            _reload_modules()
            new = Store(version=store.version + 1)
        except Exception:
            return store
        _store = new
        _stamp = stamp
        return new


def _reload_modules() -> None:
    """Re-import the model modules so source edits take effect: model
    first (the others import it), then its dependents."""
    importlib.reload(m)
    importlib.reload(ms)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_store()  # build before the port accepts requests
    yield


app = FastAPI(title="small-parts-shelf", lifespan=lifespan)


def _require_part(store: Store, name: str) -> None:
    if name not in store._by_name:
        raise HTTPException(status_code=404, detail=f"no part {name!r}")


@app.get("/api/version", response_model=Version)
def get_version() -> Version:
    return Version(version=ensure_current().version)


@app.get("/api/parts", response_model=Manifest)
def get_parts() -> Manifest:
    return get_store().manifest()


@app.get("/api/parts/{name}/steps", response_model=list[Step])
def get_steps(name: str) -> list[Step]:
    store = get_store()
    _require_part(store, name)
    return store.steps_of(name)


@app.get("/api/parts/{name}/mesh")
def get_mesh(name: str, step: int | None = None) -> Response:
    store = get_store()
    _require_part(store, name)
    try:
        data = store.mesh(name, step)
    except IndexError:
        n = len(store.sequences[ms.step_model(name)])
        raise HTTPException(
            status_code=404,
            detail=f"part {name!r} has no step {step} (0..{n - 1})",
        ) from None
    return Response(content=data, media_type="model/stl")


@app.get("/api/parts/{name}/explode-offset", response_model=ExplodeOffset)
def get_explode_offset(name: str) -> ExplodeOffset:
    store = get_store()
    _require_part(store, name)
    return ExplodeOffset(name=name, explode_offset=store.explode_offset(name))


@app.get("/api/drawings/{sheet}")
def get_drawing(sheet: str) -> FileResponse:
    filename = DRAWINGS.get(sheet)
    if filename is None:
        raise HTTPException(status_code=404, detail=f"no drawing sheet {sheet!r}")
    path = REPO / "drawings" / filename
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"sheet {sheet!r} not generated yet — run make drawings",
        )
    return FileResponse(path, media_type="image/svg+xml")


@app.post("/api/reload", response_model=Version)
def reload_model() -> Version:
    """The manual force-rebuild: unconditional (no stamp gate) and loud
    — a failure raises, while the poll's path retries silently."""
    global _store, _stamp
    with _store_lock:
        old = _current_store()
        try:
            _reload_modules()
            new = Store(version=old.version + 1)
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"reload failed, previous build keeps serving: {e}",
            ) from e
        _store = new
        _stamp = _source_stamp()
        return Version(version=new.version)


@app.get("/", include_in_schema=False)
@app.get("/viewer.html", include_in_schema=False)
def viewer_html() -> FileResponse:
    return FileResponse(HTML)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8642)
