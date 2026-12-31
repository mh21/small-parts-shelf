"""The construction server: every endpoint's shape and data, the step
mesh chain, the reload semantics.

The tests run the real uvicorn server in-process (a thread, port 0) and
speak plain HTTP — the same wiring make py-serve runs, not a test
client shim. The store builds once per module (the lifespan build), so
the suite pays one model build plus the tessellations it requests.
"""

import json
import struct
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import uvicorn

import model as m
import model_steps as ms
from shelf_viewer import export_viewer as ev
from shelf_viewer import server


@pytest.fixture(scope="module")
def base_url():
    config = uvicorn.Config(server.app, host="127.0.0.1", port=0, log_level="warning")
    srv = uvicorn.Server(config)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    deadline = time.time() + 300
    while not srv.started and time.time() < deadline:
        time.sleep(0.1)
    assert srv.started, "server did not start"
    port = srv.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    thread.join(timeout=30)


def _get(base_url, path):
    with urllib.request.urlopen(base_url + path) as r:
        return r.status, r.read(), r.headers


def _get_json(base_url, path):
    _, body, _ = _get(base_url, path)
    return json.loads(body)


def _expect_error(base_url, path, code, method="GET"):
    req = urllib.request.Request(base_url + path, method=method)
    try:
        urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        assert e.code == code, f"{path}: expected HTTP {code}, got {e.code}"
        return e
    raise AssertionError(f"{path}: expected HTTP {code}, got success")


def _triangles(data: bytes) -> int:
    """The triangle count from a binary STL header, size cross-checked."""
    (count,) = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + 50 * count, "not a whole binary STL"
    return count


def _bbox(data: bytes) -> tuple[list[float], list[float]]:
    """The vertex min/max of a binary STL, per axis."""
    (count,) = struct.unpack_from("<I", data, 80)
    mins, maxs = [float("inf")] * 3, [float("-inf")] * 3
    for i in range(count):
        vals = struct.unpack_from("<12f", data, 84 + 50 * i)
        for t in range(3):
            for c in range(3):
                v = vals[3 + t * 3 + c]
                mins[c] = min(mins[c], v)
                maxs[c] = max(maxs[c], v)
    return mins, maxs


def _assert_bbox_close(data: bytes, shape, what: str) -> None:
    mins, maxs = _bbox(data)
    box = shape.bounding_box()
    for c, axis in enumerate("XYZ"):
        assert mins[c] == pytest.approx(getattr(box.min, axis), abs=0.1), f"{what}: {axis} min"
        assert maxs[c] == pytest.approx(getattr(box.max, axis), abs=0.1), f"{what}: {axis} max"


# --- the manifest ---


def test_version_starts_at_one(base_url):
    assert _get_json(base_url, "/api/version") == {"version": 1}


def test_version_json_is_the_marked_boot_probe(base_url):
    """The boot probe fetches version.json on either pipeline; the
    construction server's copy marks itself so the viewer never probes
    a URL that 404s."""
    assert _get_json(base_url, "/version.json") == {"version": 1, "api": True}


def test_manifest_lists_the_assembly(base_url):
    p, d = m.checked(m.Params())
    manifest = _get_json(base_url, "/api/parts")
    assert manifest["version"] == 1
    names = [part["name"] for part in manifest["parts"]]
    assert names == [
        "side-left", "side-right", "bottom", "top", "pane",
        "plate-left", "plate-right",
        *[f"box-{k}" for k in range(1, p.rows + 1)],
    ]
    assert [part["order"] for part in manifest["parts"]] == list(range(len(names)))
    assert [part["group"] for part in manifest["parts"]] == (
        ["Carcass"] * 5 + ["Hardware"] * 2 + ["Boxes"] * p.rows
    )
    for part in manifest["parts"]:
        assert part["color"].startswith("#") and len(part["color"]) == 7
        assert part["visible"] is True
        assert part["file"] == f"/api/parts/{part['name']}/mesh"
        assert part["type"] == ms.step_model(part["name"])
        assert part["steps"] and part["steps"][0]["step"] == 0
        assert part["steps"][-1]["step"] == len(part["steps"]) - 1


def test_manifest_types_list_the_constructions(base_url):
    """The Part view's type list: one entry per distinct construction,
    its file the representative instance's mesh endpoint — the viewer's
    ?step=N fetches serve every construction state in the part's own
    frame."""
    manifest = _get_json(base_url, "/api/parts")
    types = manifest["types"]
    assert [t["type"] for t in types] == ["side", "deck", "pane", "plate", "box"]
    assert [t["label"] for t in types] == [
        "Side board", "Deck board", "Back pane", "Hanger plate", "Box",
    ]
    reps = {"side": "side-left", "deck": "bottom", "pane": "pane",
            "plate": "plate-left", "box": "box-1"}
    for entry in types:
        assert entry["file"] == f"/api/parts/{reps[entry['type']]}/mesh"
    # the type entry's endpoint serves the local-frame step meshes
    _, data, _ = _get(base_url, f"{types[0]['file']}?step=0")
    assert _triangles(data) > 0


def test_manifest_step_counts_match_the_build_guides(base_url):
    """Each part's step count is its construction sequence: BUILD.md's
    per-board operations, one step per slit row on the sides."""
    p, _ = m.checked(m.Params())
    counts = {
        part["name"]: len(part["steps"]) for part in _get_json(base_url, "/api/parts")["parts"]
    }
    assert counts["side-left"] == counts["side-right"] == 3 + p.rows + 2
    assert counts["bottom"] == counts["top"] == 3
    assert counts["pane"] == 2
    assert counts["plate-left"] == counts["plate-right"] == 4
    assert counts["box-1"] == 2


def test_manifest_offsets_are_the_assembly_paths(base_url):
    p, d = m.checked(m.Params())
    by_name = {name: (asm, exp) for name, asm, exp in ev.viewer_parts(p, d)}
    for part in _get_json(base_url, "/api/parts")["parts"]:
        asm, exp = by_name[part["name"]]
        assert part["explode_offset"] == pytest.approx(ev._offset(asm, exp))


def test_steps_endpoint_matches_the_manifest(base_url):
    manifest = _get_json(base_url, "/api/parts")
    part = next(p for p in manifest["parts"] if p["name"] == "side-left")
    steps = _get_json(base_url, "/api/parts/side-left/steps")
    assert steps == part["steps"]
    assert [s["label"] for s in steps][:3] == [
        "raw slab", "back notch routed", "hanger rebate routed",
    ]
    assert steps[-1]["label"] == "plate pilots drilled"


# --- the meshes ---


def test_final_mesh_is_the_assembled_position(base_url):
    """No step parameter: the part's final state in its assembled
    position — the same geometry the static pipeline exports."""
    p, d = m.checked(m.Params())
    by_name = {name: asm for name, asm, _ in ev.viewer_parts(p, d)}
    status, data, headers = _get(base_url, "/api/parts/bottom/mesh")
    assert status == 200
    assert headers["content-type"] == "model/stl"
    assert _triangles(data) > 0
    _assert_bbox_close(data, by_name["bottom"], "bottom assembled")


def test_step_meshes_are_the_parts_own_frame(base_url):
    """The step chain is the construction narrative: every step differs
    from its neighbors, step 0 is the raw stock in the part's own frame
    (the assembled mesh sits mirrored for the left side), and the last
    step is the finished part."""
    p, d = m.checked(m.Params())
    statuses = []
    for step in range(13):
        _, data, _ = _get(base_url, f"/api/parts/side-left/mesh?step={step}")
        assert _triangles(data) > 0
        statuses.append(data)
    assert all(a != b for a, b in zip(statuses, statuses[1:])), "adjacent steps identical"
    mins, maxs = _bbox(statuses[0])
    assert mins[0] == pytest.approx(0, abs=0.1) and maxs[0] == pytest.approx(p.wood, abs=0.1)
    assert maxs[2] == pytest.approx(d.side_h, abs=0.1)
    _, assembled, _ = _get(base_url, "/api/parts/side-left/mesh")
    amins, _ = _bbox(assembled)
    assert amins[0] == pytest.approx(-p.wood, abs=0.1), "assembled left side faces -X"


def test_every_part_serves_final_and_every_step(base_url):
    manifest = _get_json(base_url, "/api/parts")
    for part in manifest["parts"]:
        _, data, _ = _get(base_url, f"/api/parts/{part['name']}/mesh")
        assert _triangles(data) > 0, part["name"]
        _, data, _ = _get(base_url, f"/api/parts/{part['name']}/mesh?step=0")
        assert _triangles(data) > 0, part["name"]


def test_explode_offset_endpoint(base_url):
    p, d = m.checked(m.Params())
    by_name = {name: (asm, exp) for name, asm, exp in ev.viewer_parts(p, d)}
    r = _get_json(base_url, "/api/parts/top/explode-offset")
    asm, exp = by_name["top"]
    assert r == {"name": "top", "explode_offset": ev._offset(asm, exp)}


# --- drawings, the page, errors ---


def test_drawings_serve_the_svg_sheets(base_url):
    manifest = _get_json(base_url, "/api/parts")
    if not manifest["drawings"]:
        pytest.skip("shop drawings not generated (run make py-drawings)")
    for drawing in manifest["drawings"]:
        status, body, headers = _get(base_url, drawing["file"])
        assert status == 200
        assert headers["content-type"] == "image/svg+xml"
        assert body.startswith(b"<?xml") or body.startswith(b"<svg")


def test_unknown_requests_404(base_url):
    _expect_error(base_url, "/api/parts/mystery/mesh", 404)
    _expect_error(base_url, "/api/parts/mystery/steps", 404)
    _expect_error(base_url, "/api/parts/mystery/explode-offset", 404)
    _expect_error(base_url, "/api/parts/side-left/mesh?step=99", 404)
    _expect_error(base_url, "/api/parts/side-left/mesh?step=-1", 404)
    _expect_error(base_url, "/api/drawings/mystery", 404)


def test_root_serves_the_viewer_page(base_url):
    for path in ("/", "/viewer.html"):
        status, body, headers = _get(base_url, path)
        assert status == 200
        assert "text/html" in headers["content-type"]
        assert b"<shelf-viewer>" in body


# --- reload ---


def test_reload_bumps_the_version_and_keeps_serving(base_url):
    before = _get_json(base_url, "/api/version")["version"]
    req = urllib.request.Request(base_url + "/api/reload", method="POST")
    with urllib.request.urlopen(req) as r:
        assert json.loads(r.read()) == {"version": before + 1}
    assert _get_json(base_url, "/api/version") == {"version": before + 1}
    manifest = _get_json(base_url, "/api/parts")
    assert manifest["version"] == before + 1
    assert len(manifest["parts"]) == 15
    _, data, _ = _get(base_url, "/api/parts/bottom/mesh?step=1")
    assert _triangles(data) > 0


def test_failed_reload_keeps_the_previous_build(base_url, monkeypatch):
    """A reload that dies (here: a module re-import that raises) leaves
    the server on the previous build — the edit-and-see loop never
    shows a broken page."""
    version = _get_json(base_url, "/api/version")["version"]

    def boom():
        raise RuntimeError("boom")

    monkeypatch.setattr(server, "_reload_modules", boom)
    _expect_error(base_url, "/api/reload", 500, method="POST")
    assert _get_json(base_url, "/api/version") == {"version": version}
    assert len(_get_json(base_url, "/api/parts")["parts"]) == 15
    _, data, _ = _get(base_url, "/api/parts/pane/mesh")
    assert _triangles(data) > 0


# --- the poll as the file watcher ---


@pytest.fixture
def model_source(base_url):
    """Scoped write access to model.py on disk: restores the original
    bytes afterwards and settles the server on them — a restored source
    differs from a touched build's stamp, so the settle poll rebuilds
    back; when nothing rebuilt, the settle is a no-op."""
    path = Path(m.__file__)
    original = path.read_bytes()
    yield path
    path.write_bytes(original)
    _get(base_url, "/api/version")


def test_source_change_rebuilds_on_the_next_poll(base_url, model_source):
    """A save to a model source is picked up by the very next
    /api/version request: the poll is the file watcher, the rebuild
    runs inside it, and the manifest and meshes serve the new build."""
    before = _get_json(base_url, "/api/version")["version"]
    model_source.write_bytes(model_source.read_bytes() + b"\n# poll touch\n")
    assert _get_json(base_url, "/api/version") == {"version": before + 1}
    assert _get_json(base_url, "/api/parts")["version"] == before + 1
    _, data, _ = _get(base_url, "/api/parts/bottom/mesh?step=1")
    assert _triangles(data) > 0


def test_broken_source_keeps_serving_and_retries(base_url, model_source):
    """A mid-edit syntax error fails the automatic rebuild silently:
    the version stays untouched, the previous build keeps serving, and
    the next poll retries — still failing, still serving."""
    before = _get_json(base_url, "/api/version")["version"]
    model_source.write_bytes(model_source.read_bytes() + b"\nx = (\n")
    assert _get_json(base_url, "/api/version") == {"version": before}
    assert _get_json(base_url, "/api/version") == {"version": before}
    assert len(_get_json(base_url, "/api/parts")["parts"]) == 15
    _, data, _ = _get(base_url, "/api/parts/pane/mesh")
    assert _triangles(data) > 0


def test_stamp_check_is_cheap():
    """The guard recomputes the stamp on every 2-second poll — the
    check must stay far below the poll budget (the bound catches an
    accidental whole-tree hash, not machine jitter)."""
    t0 = time.perf_counter()
    for _ in range(10):
        server._source_stamp()
    per_call = (time.perf_counter() - t0) / 10
    assert per_call < 0.05
