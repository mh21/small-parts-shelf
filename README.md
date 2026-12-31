# small-parts-shelf

A parametric wooden rack for small-parts organizer boxes — designed in plain
[OpenSCAD](https://openscad.org) and buildable with a saw, a drill and one
straight router bit.

The reference boxes are the common _Sortimentskasten_ style organizers
(reference: the 4-pack sold as Amazon B07CBLPG65; measure yours). They
have a **stepped cross-section**: the lower part of the body
is a few millimetres narrower than the lid section. The shelf exploits
that step:

- Boxes lie flat, **lid up**, and hang in **slits routed directly into
  the side boards** — nothing sits below or between boxes. The
  compartment opening sits **between the box's two section widths**:
  each slit houses the wide lid section, its shoulder riding the slit's
  bottom cheek with the rim overlapping the groove, while the narrow
  base hangs between the sides.
- Boxes enter by **tilt**: hook the lid rim into the slit mouth at the
  front, flatten, push home; reverse to remove.
- A stepped HDF pane closes the rear — its wide section seated in the
  **continuous rear void** (one groove running edge to edge, deepened to
  the full stock width by the rebate above its start line) — stopping
  each box at the end of its travel and keeping the carcass square. The pane fills its grooves exactly: its back face
  sits flush with the boards' back plane. The hanger plates need no pane
  cutout: the pane steps narrow just below them, its narrow upper
  section clears the plates' inner edges laterally, and the plates sit
  recessed in the rebate with their crowns flush with the same back
  plane.

The layout is a single-column tower — the number of rows is a
parameter; the default is 8 levels (two 4-packs stacked). A second
column would need a partition board carrying grooves on both faces, and
twice the groove depth exceeds the stock thickness, leaving nothing —
single-column is inherent to the construction. Both side boards fit one
standard plank.

**Status:** the model renders every part — side boards, deck boards, the
pane — plus the unfolded net and the assembled carcass with boxes, an
exploded toggle, true-scale shop drawings with parametric dimensions,
and a routing pass table in the echo.

## Parts

| Part                   | Cuts                                                                             |
| ---------------------- | -------------------------------------------------------------------------------- |
| Side boards × 2        | full-height back notch, one slit per row, hanger-plate rebate, joinery + pilot holes |
| Bottom + top board × 2 | back notch, end dowel holes and screw pilots                                     |
| Back pane × 1          | sawn to the stepped outline                                                      |

### Side boards (`part = "side"`)

One drawing serves both sides: each board is routed on its inner face, and
the second board is simply flipped in use — both physical boards are
identical.

- **Back notch** — `notch_depth` deep (the pane's nailing land is this
  wide; the rear rim keeps the rest of the thickness) and exactly wide
  enough to seat the pane flush (`pane_t` plus `notch_width_clear`, zero
  by default — the pane's back face lands on the boards' back plane;
  bump the clear if the HDF binds on entry), along the back edge of the
  inner face, running **edge to edge the full board height** — one
  rail-offset pass with no stop block: offset the guide so the bit
  removes exactly `notch_width` from the edge, the bit partially
  overhanging the edge when the notch is narrower than the bit. Above
  the rebate's start line this changes nothing: the hanger-plate
  rebate, cut from its stop block at the same depth setting and at
  least the groove's width, already removes that strip — the final
  solid is identical to a stopped notch, a property the Python suite
  proves by symmetric difference. The groove's land runs continuous
  from the bottom edge to the top, so the pane's wide section seats in
  one void spanning right up to its step.
- **Slits** — one per row, housing the lid section: `box.z − lower_h +
slit_top_clear` tall and `slit_depth` deep, running the full depth from
  the front edge until they merge into the back notch — no stopped cuts,
  no end blocks. Row _k_'s bottom cheek sits at `cheek_1 + (k − 1) ×
pitch`, where the first cheek sits the hanging base plus the
  tilt-entry clearance above the bottom board; the lid's shoulder
  rides the cheek, the rim overlapping the
  groove by `lid_overlap`. The box's lateral play is the tighter of the
  base's clearance (`base_side_clear`) and the groove clearance
  (`slit_depth − lid_overlap`) — groove depth costs no play while the
  grooves stay looser than the base. `slit_depth` defaults to
  `notch_depth`: one router plunge setting for every groove and a
  seamless slit-to-notch floor at the merge; diverge only for a reason,
  such as minimal routing. The slit height exceeds the bit diameter:
  route each slit in two stacked passes against a guide rail, offset by
  roughly `slit_h − bit_d` so the passes overlap; the lower pass's floor
  is the finished bearing cheek.
- **Joinery documentation** (toggles `show_dowels`, `show_screws`) — per
  corner zone (the bottom and top board bands): two dowel holes in the
  inner face for 8 × 40 mm fluted beech dowels (20 mm into each board),
  and two ø4.5 mm screw through-holes for the 4.5 × 60 mm countersunk
  screws that pull the bottom and top boards' ends against the sides.
  The screws land in ø3 pilots in the deck boards' end faces —
  clearance holes in the through-board, pilots in the receiving board
  (the softwood rule: a pilot at roughly two-thirds of the shank).
  Glue and screws carry the joints; the dowels are optional.
- **Hanger-plate rebate** — the rear band's face routed `plate_emboss`
  deep across the full stock width, from its stop block (the design's
  only one) to the top edge (open there): the plate sits recessed with
  its crown's back face flush with the wood's back plane, positioned at
  install from the echoed keyhole center and screwed into the floor's
  solid backing. Two foolproof rail passes cut it — the bit's own width
  plus a shaving pass for the rest — and the plunge depth shares its
  router setting with the pane groove's width. The rebate swallows the
  groove's strip above its start line — at least the groove's width, at
  the same depth setting — so the full-height notch is identical to a
  stopped one and the land runs continuous for the pane.
- **Wall-mount documentation** (toggle `wall_mount`) — the keyhole hanger
  plate; see [Wall-mounting](#wall-mounting).

### Bottom and top boards (`part = "bottom"`, `part = "top"`)

Purely structural — no box touches them. They span between the side boards
and are screwed (and optionally doweled) in place. The two pieces are
identical: each carries the back notch on its inner face and is simply
flipped at assembly — the bottom board's top face, the top board's bottom
face. Dowel holes in each end face match the side boards' corner
zones, and screw pilots in each end face match the side boards'
through-holes — clearance holes in the through-board, pilots in the
receiving board.

## Rendering

Plain OpenSCAD (tested with 2021.01), no libraries. The Makefile
reproduces every committed view — the net and assembly views
preview-rendered so the material colors show, the per-part technical
views CGAL-rendered:

```console
$ make renders
```

Each target wraps one `openscad` invocation; this is their shape:

```console
$ openscad -o side.png -D 'part="side"' --imgsize=1200,900 \
    --viewall --autocenter --projection=p shelf.scad
```

The default `part = "all"` unfolds the carcass paper-box-style into one
flat layout — side, bottom, side, top in ring order, plus the pane
unfolded behind the bottom board — with every routed face up, every back
edge on the same line, and a small gap separating the panels, so a single
view shows the full cut set. The top board appears inner-face-up because
the two deck pieces are identical. Switch parts with `-D 'part="side"'` /
`-D 'part="bottom"'` / `-D 'part="top"'` / `-D 'part="pane"'`, or render
the assembled carcass — boxes, pane and hanger plates in position — with
`-D 'part="assembly"'`; the `exploded` toggle spreads the parts along
their assembly paths. Each individual value renders one part cleanly for
inspection and PNG/SVG export. For live editing, run the OpenSCAD GUI
beside your editor and enable _Design → Automatic Reload and Preview_.

### Shop drawings

`make svg` writes the true-scale shop drawings — the side board's inner
and rear faces, the deck board, and the pane — as SVG line-work with
dimension lines, leader callouts for every drilled feature, and a
conventions line stating each drawing's measurement frame:

```console
$ make svg
```

Every dimension label derives from the model's parameters: the `dim()`
helper builds the line, arrowheads and `text(str(value))` label from
the same values the geometry uses, so a drawing cannot disagree with
the model (toggle `show_dims` for bare outlines). The SVG's units are
millimetres — print at 100%, never fit-to-page, tiling the tall panels
across sheets — then lay the routed board on the printout to verify
feature positions before assembly. The drawings regenerate from the
parameters on every `make svg`.

The committed images under [`renders/`](renders/) were produced this way.
The net and assembly views use flat material colors — wood-tone boards
and pane, metal plates — as hints only; the per-part technical views
render in the viewer's natural shading for crisp edge reading. The
`show_pane` toggle hides the pane in the assembly view, so the boxes
read straight through the carcass; the net and pane views always show
it. Photorealistic rendering is out of scope (export STL and render in
Blender or similar).

### Python implementation

The [`python/`](python/) directory holds a second implementation of the
same model in [build123d](https://build123d.readthedocs.io) (Python on
OpenCASCADE), ported one-for-one from `shelf.scad`: the same parameter
block, derived-value chain and guard asserts; the same parts and cut-list
echo; the verification suite as pytest running in-process B-Rep queries;
PNG renders of the key views; and the true-scale SVG shop drawings built
with build123d's native dimension annotations. The model modules sit at
the top of `python/`, the test suite in `python/tests/`, and the serving
pieces — the construction server, the static exporter and the viewer
page they serve — in [`python/shelf_viewer/`](python/shelf_viewer/). A
CAD-toolkit comparison
found build123d the stronger stack for verification- and drawing-heavy
work like this design — exact B-Rep queries replace STL-parsed checks,
and native dimension lines replace hand-built drawing primitives — while
OpenSCAD keeps the edge for small, drawing-free models. `shelf.scad`
stays the reference implementation; an echo-parity test in the pytest
suite keeps the two in lockstep. Run it with
[uv](https://docs.astral.sh/uv/) (the render step needs a headless
browser — `uv run --project python python -m playwright install
chromium` once):

```console
$ make py-model py-test py-render py-drawings
```

`make py-serve` starts a construction server ([FastAPI](https://fastapi.tiangolo.com),
a dev-only dependency) that builds the model in-process and serves it on demand: the part
manifest (each instance tagged with its construction type), every construction's steps in
BUILD.md's bench order — raw slab, back notch, hanger rebate, one step per slit row,
joinery, plate pilots — each state tessellated to a mesh on request, plus the SVG shop
sheets. The viewer it opens navigates four views from its sidebar: **Assembly** (the
whole construction with per-instance show/hide checkboxes), **Exploded** (the same
construction animating apart along its assembly paths — the ~300 ms explode ease is the
view transition), **Part** — one entry per part type (side board, deck board, back
pane, hanger plate, box), shown alone at the origin in its local frame with a step
browser: scrub the construction with the slider or the prev/next buttons, every routing
and drilling pass changing the model in place, with the step's label as the readout —
and **Drawings** (the sheet list in the sidebar picks the shop drawing;
the main panel shows the bare true-scale SVG, which carries its own
dimensions and callouts). The page polls
the server's version endpoint every two seconds, and that poll is the file watcher:
the endpoint stamps the imported model sources (`model.py`, `model_steps.py`) with a
content hash, and a save that changes them rebuilds the model inside the poll — the
open tab updates within one poll cycle, with `make py-serve` alone as the live loop.
A broken save (a syntax error mid-edit) keeps the previous build serving until the
sources parse again. `POST /api/reload` remains the manual force-rebuild.

`make py-view` serves the same viewer from static exports instead — per-part STLs, one
local-frame STL per part type, the SVG shop sheets, manifest and version counter
written by `make py-view-export` — with the Part view showing each type's finished
part and the step browser waiting for the construction server; it runs from any static
file server.
The viewer is built with Lit
web components and three.js, both from CDN — no build step, and it picks its data
source (the API or the static files) automatically at boot.

## Parameters

The defaults in `shelf.scad`'s parameter block are the measured build
values — each marked as measured in its comment — with the tunables as
documented choices.

| Parameter                              | Meaning                                                                                                                                                                              |           |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| `box`                                  | Lid-section outer dims: width (across the shelf) × depth × height                                                                                                                    | _measure_ |
| `lower_h`                              | Height of the narrower lower box section                                                                                                                                             | _measure_ |
| `step`                                 | How much narrower the lower section is, per side                                                                                                                                     | _measure_ |
| `rows`                                 | Layout: shelf levels                                                                                                                                                                 | choose    |
| `merge_margin`                         | The rebate's start line clears the neighboring slit lines by this                                                                                                               | choose    |
| `rebate_clear`                         | The rebate starts this far below the plate's bottom edge                                                                                                                             | choose    |
| `screw_web_margin`                     | The plate screws' rims clear the top slit's cheek and ceiling by this                                                                                                                | choose    |
| `wood`                                 | Side/bottom/top stock thickness                                                                                                                                                      | _measure_ |
| `pane_t`                               | HDF pane thickness                                                                                                                                                                   | _measure_ |
| `bit_d`                                | Straight router bit diameter; sets the slit two-pass offset                                                                                                                          | _measure_ |
| `notch_depth`                          | Back-notch depth into the board thickness; sized to the plate's centered line so the back view carries one offset; the pane's nailing land is this wide                              | choose    |
| `slit_depth`                           | Groove depth into the board thickness; equals `notch_depth` by default — one plunge setting for every groove                                                                         | choose    |
| `vert_clear`                           | Vertical gap above each box's lid, under the next box's hanging base — and under the first box's base, above the bottom board (the tilt-entry clearance, uniform bottom/between/top) | tune      |
| `front_recess`                         | Box front sits this far behind the carcass front                                                                                                                                     | tune      |
| `base_side_clear`                      | Play between each box's hanging base and the sides' inner faces, per side                                                                                                            | tune      |
| `slit_top_clear`                       | Play above the lid section inside its slit                                                                                                                                           | tune      |
| `pane_side_clear`                      | Pane side play, per side: groove reach and clearance between the sides                                                                                                               | tune      |
| `pane_plate_clear`                     | Pane step's gap below the hanger plate's bottom edge                                                                                                                                 | tune      |
| `notch_width_clear`                    | Back-notch width beyond the pane thickness; zero seats the pane flush with the back plane — bump it if the HDF binds on entry                                                        | tune      |
| `wall_mount`                           | Keyhole-plate wall-mount documentation on/off                                                                                                                                        | choose    |
| `exploded`                             | "assembly" view: spread the parts along their assembly paths                                                                                                                         | choose    |
| `show_pane`                            | "assembly" view: hide the pane to see the boxes through the carcass                                                                                                                  | choose    |
| `show_dowels`, `show_screws`           | Joinery hole documentation on/off                                                                                                                                                    | choose    |
| `plate_len` … `keyhole_total`, `csk_d` | Keyhole hanger plate dims, keyhole geometry, and the screw holes' countersink mouth                                                                                                  | _measure_ |

## Building it

The build packet — stock nesting against standard plank sizes, the
hardware schedule, the per-board walkthroughs from raw stock to finished
part (cuts, routing setups, stop-block lines, drilling, the 1:1 print
verification), and the plate install — lives in
[BUILD.md](BUILD.md).

## Cut list

The model is the single source of numeric truth: every render echoes the
complete cut list — board sizes, slit height, depth and pitch, notch
dimensions, the pane's stepped cut dims, the routing pass table per board,
wall-screw positions — to the console (the example in
[Rendering](#rendering) shows how). Trust the echo, not this README: the
defaults are the measured build values, and the echo recomputes every
number from whatever you feed it.

## Wall-mounting

The default 8-row tower is taller than its footprint — anchor it. The
`wall_mount` toggle documents a keyhole hanger plate
(_Schrankaufhänger mit Schlüssellochung_, picture-frame style; example:
QUARKZMAN B0F5BCSFS5) on each side board's rear edge:

- The side boards' back notch runs edge to edge; the hanger-plate
  rebate starts at the design's only stop block and — cut at the same
  depth setting and at least the groove's width — already removes the
  groove's strip above its line, so the final solid is identical to a
  stopped notch and the land runs continuous. The plate sits
  recessed in that rebate — full stock width, as deep as the plate is
  thick, running to the top edge (open there) — so the crown's back face
  is flush with the wood's back plane, and the floor keeps most of the
  stock thickness as uniform backing under the plate's whole footprint;
  the model asserts the plate rides the rebate and stays under the top
  edge. The plate's position is set at install: mark the echoed
  keyhole-center height on the rear band and screw through the plate's
  holes into the backing.
- The plate straddles the topmost slit, centered on it: its fastening
  screws land in the webs below and above the slit (the model asserts
  their rims clear the slit's cheek and ceiling), the plate's body
  floats over the slit's void, and the keyhole rides the slit's band —
  the wall screw's head lives in the emboss pocket, so the open void
  behind the plate carries nothing. The gap above the top box matches
  the inter-box clearance, so the top box tilts in like every other.
  Wide round entry at the bottom, narrow slot rising above it.
- The whole back is coplanar — the boards' rear faces, the pane, and the
  plate crowns all bear on the wall at once. The wall screws' heads live
  inside the plates' embossed keyhole pockets, needing no clearance
  beyond the wall: a head that fits within the pocket depth (a countersunk
  4 mm screw's does, with a millimetre to spare under the pocket floor)
  lets the screws be driven flush with the wall, the heads hidden inside
  the embosses. The wall must be locally flat where the shelf lands; a
  whisker of drive-depth gap is the adjustment when it isn't.
- Hang the carcass on two wall screws in plugs: their heads pass through
  the plates' wide round holes, then the settling carcass rises the
  shanks into the narrow slots, where gravity wedges them. Lift the
  shelf up and off to remove.
- Mark the wall from the echoed positions: every render prints the
  wall-screw spacing and the keyhole-center height above the bottom
  edge; hung, the shelf settles `keyhole_drop` lower.

Free-standing works for short towers (a few rows); add rubber feet.

## Measure before cutting

The model ships with the author's measured values as defaults — a build
using the same boxes, stock, bit, and plates can trust them. Building
with anything else, verify each value against your own materials before
cutting: every parameter's comment in `shelf.scad` is a caliper
instruction naming exactly what to put the calipers on.

- **The boxes** — outer dims including lid and latch overhang → `box`;
  the lid section's thickness and the per-side step → `lid_h`, `step`.
- **Stock and tooling** — the side/bottom/top stock, the router bit,
  the HDF pane → `wood`, `bit_d`, `pane_t`.
- **The hanger plates** — the `plate_*` and `keyhole_*` parameters
  cover the stadium outline (overall length as mounted and width), the
  base and embossed thicknesses, the keyhole's entry diameter, slot
  width, and full height, the entry's offset from the plate's lower
  end, the screw holes' spacing and shaft diameter, and their stamped
  countersink mouths.
- **The clearances** — the tunables are bench judgments, adjusted until
  the boxes slide and seat the way you like: the tilt-entry gap
  (`vert_clear`), the lateral play (`base_side_clear`), the pane's
  seating feel (`notch_width_clear`).

## License

MIT — see [LICENSE](LICENSE).
