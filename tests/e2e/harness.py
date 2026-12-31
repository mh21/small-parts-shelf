"""The e2e craft shared by every scenario module.

Camera assertions settle-poll: the damped OrbitControls glide leaves a
tail a fixed sleep would smear into comparisons, so the camera is
polled until stationary — and baselines for tight comparisons settle
below the comparison tolerance. Reset assertions compare against a
RECORDED fresh-boot pose, never a recomputation from the fit
derivation: a recomputed expectation drifts with the implementation
and hides constant drift.

Screenshots are the only pixel evidence — a WebGL canvas without
preserveDrawingBuffer reads back blank through drawImage, so the
composited screenshot is probed with PIL, never an in-page readback.
The hue buckets (SteelBlue box faces, BurlyWood pane) answer WHICH
face the camera shows; the pure-white count answers whether the
lighting rig blows out.

The home direction is imported from woodkit.render — test_render.py pins
that constant equal to the page's HOME_POSITION, so the harness cannot
drift from the page it drives.
"""

import json
import math
import struct
import time
import urllib.request

from PIL import Image

from woodkit.render import HOME

HOME_N = math.sqrt(sum(x * x for x in HOME))
HOME_DIR = [x / HOME_N for x in HOME]

ROOT = "document.querySelector('shelf-viewer')"
CANVAS = f"{ROOT}.renderRoot.querySelector('viewer-canvas')"
SIDEBAR = f"{ROOT}.renderRoot.querySelector('part-sidebar')"

# The whole viewer state in one evaluate: view, solo part, meshes,
# camera, and the sidebar's shape (which sections exist, which buttons
# render, what the radios and checkboxes say).
STATE = """
() => {
  const r = %s, c = %s, s = %s;
  const bbox = (m) => {
    m.geometry.computeBoundingBox();
    const b = m.geometry.boundingBox;
    return [[b.min.x, b.min.y, b.min.z], [b.max.x, b.max.y, b.max.z]];
  };
  return {
    view: r.view, selectedType: r.selectedType, stepIndex: r.stepIndex,
    version: r.version, status: r.status, selectedDrawing: r.selectedDrawing,
    solo: r.solo ? {type: r.solo.type, step: r.solo.step, version: r.solo.version} : null,
    soloMesh: c.soloMesh ? {name: c.soloMesh.name, bbox: bbox(c.soloMesh),
                            tris: c.soloMesh.geometry.attributes.position.count / 3} : null,
    visibleCount: [...c.meshes.values()].filter(m => m.visible).length,
    hiddenNames: [...c.meshes.values()].filter(m => !m.visible).map(m => m.name),
    meshPos: Object.fromEntries([...c.meshes.entries()].map(
      ([n, m]) => [n, [m.position.x, m.position.y, m.position.z]])),
    progress: c.explodeProgress,
    cam: [c.camera.position.x, c.camera.position.y, c.camera.position.z],
    target: [c.controls.target.x, c.controls.target.y, c.controls.target.z],
    activeView: s.renderRoot.querySelector('#viewsel button.active')?.textContent,
    steplabel: s.renderRoot.querySelector('#steplabel')?.textContent || null,
    viewButtons: [...s.renderRoot.querySelectorAll('#viewsel button')].map(
      b => b.textContent),
    hasModesel: !!s.renderRoot.querySelector('#modesel'),
    sidebarChildren: [...s.renderRoot.children].map(
      e => e.id || e.tagName.toLowerCase()),
    hasStepper: !!s.renderRoot.querySelector('#stepctl'),
    hasParts: !!s.renderRoot.querySelector('#parts'),
    hasTypes: !!s.renderRoot.querySelector('#types'),
    hasSheets: !!s.renderRoot.querySelector('#sheets'),
    sheetRadios: [...s.renderRoot.querySelectorAll('#sheets input[type=radio]')]
      .map(i => i.value),
    checkedSheet: s.renderRoot.querySelector('#sheets input:checked')?.value ?? null,
    hasFit: [...s.renderRoot.querySelectorAll('button')].some(
      b => b.textContent.trim() === 'Fit view'),
    hasReset: [...s.renderRoot.querySelectorAll('button')].some(
      b => b.textContent.trim() === 'Reset view'),
    typeRadios: [...s.renderRoot.querySelectorAll('#types input[type=radio]')].map(
      i => i.value),
    checkboxes: s.renderRoot.querySelectorAll('input[type=checkbox]').length,
    groups: [...s.renderRoot.querySelectorAll('#parts .group')].map(g => g.textContent),
    statusText: s.renderRoot.querySelector('#status')?.textContent,
  };
}
""" % (ROOT, CANVAS, SIDEBAR)

SOLO_READY = """
() => {
  const r = document.querySelector('shelf-viewer');
  const c = r.renderRoot.querySelector('viewer-canvas');
  return c.soloMesh !== null && r.solo.version === r.version && r.view === 'part';
}
"""

# The union box of what the canvas currently shows (visible assembly
# meshes at their live positions — explode offsets included — plus the
# solo mesh in the Part view). The meshes are translation-only children
# of the untransformed scene, so world box = local box + position.
VISIBLE_BOX = """
() => {
  const c = %s;
  const meshes = [...c.meshes.values()].filter(m => m.visible);
  if (c.soloMesh) meshes.push(c.soloMesh);
  const mins = [Infinity, Infinity, Infinity], maxs = [-Infinity, -Infinity, -Infinity];
  for (const m of meshes) {
    m.geometry.computeBoundingBox();
    const b = m.geometry.boundingBox;
    const lo = [b.min.x + m.position.x, b.min.y + m.position.y, b.min.z + m.position.z];
    const hi = [b.max.x + m.position.x, b.max.y + m.position.y, b.max.z + m.position.z];
    for (let k = 0; k < 3; k++) {
      mins[k] = Math.min(mins[k], lo[k]);
      maxs[k] = Math.max(maxs[k], hi[k]);
    }
  }
  return {mins, maxs};
}
""" % CANVAS


def near(a, b, tol):
    """Componentwise closeness within tol."""
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def fetch(url):
    """A GET body from the server."""
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def post_reload(base_url):
    """POST /api/reload; returns the bumped version."""
    req = urllib.request.Request(base_url + "/api/reload", method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["version"]


def wait_version(page, version, timeout=30000):
    """Wait until the page's poll has picked up the given version."""
    page.wait_for_function(
        f"document.querySelector('shelf-viewer').version === {version}",
        timeout=timeout,
    )


def stl_bbox(data: bytes):
    """The vertex min/max of a binary STL, whole-file cross-checked."""
    (count,) = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + 50 * count, "not a whole binary STL"
    mins, maxs = [1e9] * 3, [-1e9] * 3
    for i in range(count):
        vals = struct.unpack_from("<12f", data, 84 + 50 * i)
        for t in range(3):
            for c in range(3):
                v = vals[3 + 3 * t + c]
                mins[c] = min(mins[c], v)
                maxs[c] = max(maxs[c], v)
    return mins, maxs


def bbox_center_span(mins, maxs):
    """The bbox center and its diagonal — the fit derivation's inputs."""
    center = [(a + b) / 2 for a, b in zip(mins, maxs)]
    span = math.sqrt(sum((b - a) ** 2 for a, b in zip(mins, maxs)))
    return center, span


def expected_home_pose(center, span, fov=45.0):
    """The pose Reset view must land on: the home direction at the
    framed distance (span*1.2 / (2 tan(fov/2))), orbit target at the
    content center — the same derivation as the boot fit."""
    dist = span * 1.2 / (2 * math.tan(math.radians(fov / 2)))
    cam = [c + d * dist for c, d in zip(center, HOME_DIR)]
    return cam, center, dist


def cam_dir(cam6):
    """The unit direction from orbit target to camera."""
    d = [p - t for p, t in zip(cam6[:3], cam6[3:])]
    n = math.sqrt(sum(x * x for x in d))
    return [x / n for x in d]


def angle_deg(a, b):
    cos = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))
    return math.degrees(math.acos(cos))


# --- page helpers (native DOM through the shadow roots) ---


def click_view(page, which):
    page.evaluate(
        """(w) => {
          const s = %s;
          [...s.renderRoot.querySelectorAll('#viewsel button')]
            .find(b => b.textContent === w).click();
        }""" % SIDEBAR,
        which,
    )


def toggle_part(page, name):
    page.evaluate(
        """(name) => {
          const s = %s;
          [...s.renderRoot.querySelectorAll('#parts label')]
            .find(l => l.textContent.trim() === name).querySelector('input').click();
        }""" % SIDEBAR,
        name,
    )


def select_type(page, key):
    page.evaluate(
        """(k) => {
          const s = %s;
          s.renderRoot.querySelector(`#types input[value=${k}]`).click();
        }""" % SIDEBAR,
        key,
    )


def set_step(page, step):
    page.evaluate(
        """(v) => {
          const s = %s;
          const input = s.renderRoot.querySelector('#stepctl input[type=range]');
          input.value = String(v);
          input.dispatchEvent(new Event('input', {bubbles: true}));
        }""" % SIDEBAR,
        step,
    )


def click_fit(page):
    page.evaluate(
        """() => {
          const s = %s;
          [...s.renderRoot.querySelectorAll('button')]
            .find(b => b.textContent.trim() === 'Fit view').click();
        }""" % SIDEBAR,
    )


def click_reset(page):
    page.evaluate(
        """() => {
          const s = %s;
          [...s.renderRoot.querySelectorAll('button')]
            .find(b => b.textContent.trim() === 'Reset view').click();
        }""" % SIDEBAR,
    )


def click_sheet(page, i):
    page.evaluate(
        """(i) => {
          const s = %s;
          [...s.renderRoot.querySelectorAll('#sheets input[type=radio]')][i].click();
        }""" % SIDEBAR,
        i,
    )


def orbit_away(page):
    """A wild orbit: a full drag across the canvas."""
    box = page.locator("viewer-canvas").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx + 320, cy - 200, steps=25)
    page.mouse.move(cx - 140, cy + 120, steps=25)
    page.mouse.up()


def settled_cam(page, timeout=15.0, tol=0.01, interval=0.2):
    """Poll the camera (position + orbit target) until it is stationary.
    The damped orbit glides asymptotically; a fixed sleep leaves a tail
    that muddies pose comparisons."""
    def read():
        return page.evaluate(
            f"() => {CANVAS}.camera.position.toArray()"
            f".concat({CANVAS}.controls.target.toArray())"
        )

    prev = read()
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(interval)
        cur = read()
        if near(cur, prev, tol):
            return cur
        prev = cur
    return prev


def drawings_state(page):
    return page.evaluate(
        """() => {
          const r = document.querySelector('shelf-viewer');
          const d = r.renderRoot.querySelector('drawings-panel');
          const s = r.renderRoot.querySelector('part-sidebar');
          const img = d.renderRoot.querySelector('img');
          return {canvasHidden: r.renderRoot.querySelector('viewer-canvas')
                    .classList.contains('hidden'),
                  panelHidden: d.classList.contains('hidden'),
                  loaded: img !== null && img.naturalWidth > 0,
                  imgSrc: img ? img.getAttribute('src') : null,
                  panelChildren: [...d.renderRoot.children].map(
                    e => e.id || e.tagName.toLowerCase()),
                  hasTabs: !!d.renderRoot.querySelector('#tabs'),
                  sheetRadios: [...s.renderRoot.querySelectorAll(
                    '#sheets input[type=radio]')].map(i => i.value),
                  inputCount: s.renderRoot.querySelectorAll('#sheets input').length,
                  checkedSheet: s.renderRoot.querySelector(
                    '#sheets input:checked')?.value ?? null,
                  selectedLabel: s.renderRoot.querySelector(
                    '#sheets label.selected')?.textContent.trim() ?? null,
                  selected: r.selectedDrawing};
        }"""
    )


def blowout(page, shots, tag, sign):
    """Screenshot the model head-on (front +Y / back -Y); returns
    (pure_white_count, distinct_colors) with the screenshot path."""
    dist = page.evaluate(
        f"() => {CANVAS}.camera.position.distanceTo({CANVAS}.controls.target)"
    )
    page.evaluate(
        """([sign, dist]) => {
          const c = %s;
          const t = c.controls.target;
          c.camera.position.set(t.x, t.y + sign * dist, t.z);
          c.controls.update();
        }""" % CANVAS,
        arg=[sign, dist],
    )
    page.wait_for_timeout(250)
    path = shots / f"{tag}.png"
    page.locator("viewer-canvas").screenshot(path=path)
    img = Image.open(path).convert("RGB")
    pixels = list(img.getdata())
    white = sum(1 for p in pixels if p == (255, 255, 255))
    return white, len(set(pixels)), path


def hue_bucket_fractions(png_path):
    """(blue, pane) pixel fractions of a composited screenshot — the
    SteelBlue box faces vs the BurlyWood pane, the front-vs-back
    probe: it proves WHICH face the camera shows, where a pose assert
    alone would pass with the subject hidden."""
    img = Image.open(png_path).convert("RGB")
    pixels = list(img.getdata())
    blue = sum(1 for r, g, b in pixels if b > r + 20 and b > g + 10)
    pane = sum(1 for r, g, b in pixels
               if r > 150 and g > 120 and b < 160 and r >= g > b)
    return blue / len(pixels), pane / len(pixels)
