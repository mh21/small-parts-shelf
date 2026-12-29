# small-parts-shelf

A parametric wooden rack for small-parts organizer boxes — designed in plain
[OpenSCAD](https://openscad.org) and buildable with a saw, a drill and one
straight router bit.

The reference boxes are the common _Sortimentskasten_ style organizers
(reference: the 4-pack sold as Amazon B07CBLPG65 — the vendor's listed
dims are in the [measure checklist](#measure-before-cutting); measure
yours). They have a **stepped cross-section**: the lower part of the body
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
- A stepped HDF pane closes the rear — its wide section riding the
  **continuous rear void** (the groove below the shared stop line, the
  rebate above) — stopping each box at the end of its travel and keeping
  the carcass square. The pane fills its grooves exactly: its back face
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
exploded toggle, and a routing pass table in the echo.

## Parts

| Part                   | Cuts                                                                             |
| ---------------------- | -------------------------------------------------------------------------------- |
| Side boards × 2        | stopped back notch, one slit per row, hanger-plate rebate, joinery + pilot holes |
| Bottom + top board × 2 | back notch, end dowel holes                                                      |
| Back pane × 1          | sawn to the stepped outline; slides in from behind                               |

### Side boards (`part = "side"`)

One drawing serves both sides: each board is routed on its inner face, and
the second board is simply flipped in use — both physical boards are
identical.

- **Back notch** — `notch_depth` deep (the pane's nailing land is this
  wide; the rear rim keeps the rest of the thickness) and exactly wide
  enough to seat the pane flush (`pane_t` plus `notch_width_clear`, zero
  by default — the pane's back face lands on the boards' back plane;
  bump the clear if the HDF binds on entry), along the back edge of the
  inner face, stopped at the **shared stop-block line** where the
  hanger-plate rebate takes over: `notch_stop` sits in the top web —
  the model asserts it clears the second-top slit's ceiling and stays
  below the top slit's cheek, so every lower slit merges into the
  notch and the top slit merges into the rebate. One rail-offset pass
  against the same stop block the rebate uses — offset the guide so the bit removes exactly `notch_width` from
  the edge, the bit partially overhanging the edge when the notch is
  narrower than the bit. The stopped end stays square because the
  rebate's cut removes the strip where the bit's rounded runout would
  form: no scallop exists, and the groove's land runs continuous from
  the bottom edge to the top, so the pane's wide section rides one void
  right up to its step.
- **Slits** — one per row, housing the lid section: `box.z − lower_h +
slit_top_clear` tall and `slit_depth` deep, running the full depth from
  the front edge until they merge into the back notch — no stopped cuts,
  no end blocks. Row _k_'s bottom cheek sits at `cheek_1 + (k − 1) ×
pitch`, where the first cheek clears the bottom board by the hanging
  base; the lid's shoulder rides the cheek, the rim overlapping the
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
  deep across the full stock width, from the shared stop-block line
  (where the notch's pass ends) to the top edge (open there — no second
  stop block): the plate sits recessed with its crown's back face flush
  with the wood's back plane, positioned at install from the echoed
  keyhole center and screwed into the floor's solid backing. Two
  foolproof rail passes cut it — the bit's own width plus a shaving
  pass for the rest — and the plunge depth shares its router setting
  with the pane groove's width. The rebate swallows the notch's stopped
  end: the bit's rounded runout lands inside its cut, so no scallop
  forms and the land runs continuous for the pane.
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
dimension annotations:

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
The net and assembly views use flat material colors — wood-tone boards,
ply-tone pane, metal plates — as hints only; the per-part technical views
render in the viewer's natural shading for crisp edge reading. The
`show_pane` toggle hides the pane in the assembly view, so the boxes
read straight through the carcass; the net and pane views always show
it. Photorealistic rendering is out of scope (export STL and render in
Blender or similar).

## Parameters

All defaults are clearly-commented placeholders in `shelf.scad`'s
parameter block — replace the measured ones before cutting wood.

| Parameter                    | Meaning                                                                                                                                                                              |           |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| `box`                        | Lid-section outer dims: width (across the shelf) × depth × height                                                                                                                    | _measure_ |
| `lower_h`                    | Height of the narrower lower box section                                                                                                                                             | _measure_ |
| `step`                       | How much narrower the lower section is, per side                                                                                                                                     | _measure_ |
| `rows`                       | Layout: shelf levels                                                                                                                                                                 | choose    |
| `merge_margin`               | The shared stop line's bounds clear the neighboring slit lines by this                                                                                                               | choose    |
| `rebate_clear`               | The rebate starts this far below the plate's bottom edge                                                                                                                             | choose    |
| `screw_web_margin`           | The plate screws' rims clear the top slit's cheek and ceiling by this                                                                                                                | choose    |
| `wood`                       | Side/bottom/top stock thickness                                                                                                                                                      | _measure_ |
| `pane_t`                     | HDF pane thickness                                                                                                                                                                   | _measure_ |
| `bit_d`                      | Straight router bit diameter; sets the slit two-pass offset                                                                                                                          | _measure_ |
| `notch_depth`                | Back-notch depth into the board thickness; sized to the plate's centered line so the back view carries one offset; the pane's nailing land is this wide                              | choose    |
| `slit_depth`                 | Groove depth into the board thickness; equals `notch_depth` by default — one plunge setting for every groove                                                                         | choose    |
| `vert_clear`                 | Vertical gap above each box's lid, under the next box's hanging base — and under the first box's base, above the bottom board (the tilt-entry clearance, uniform bottom/between/top) | tune      |
| `front_recess`               | Box front sits this far behind the carcass front                                                                                                                                     | tune      |
| `base_side_clear`            | Play between each box's hanging base and the sides' inner faces, per side                                                                                                            | tune      |
| `slit_top_clear`             | Play above the lid section inside its slit                                                                                                                                           | tune      |
| `pane_side_clear`            | Pane side play, per side: groove reach and clearance between the sides                                                                                                               | tune      |
| `pane_plate_clear`           | Pane step's gap below the hanger plate's bottom edge                                                                                                                                 | tune      |
| `notch_width_clear`          | Back-notch width beyond the pane thickness; zero seats the pane flush with the back plane — bump it if the HDF binds on entry                                                        | tune      |
| `wall_mount`                 | Keyhole-plate wall-mount documentation on/off                                                                                                                                        | choose    |
| `exploded`                   | "assembly" view: spread the parts along their assembly paths                                                                                                                         | choose    |
| `show_pane`                  | "assembly" view: hide the pane to see the boxes through the carcass                                                                                                                  | choose    |
| `show_dowels`, `show_screws` | Joinery hole documentation on/off                                                                                                                                                    | choose    |
| `plate_len` … `keyhole_off`  | Keyhole hanger plate dims and keyhole offset                                                                                                                                         | _measure_ |

## Building it

The build packet — stock nesting against standard plank sizes, the
per-board walkthroughs from raw stock to finished part (cuts, routing
setups, stop-block lines, drilling, the 1:1 print verification), and the
plate install — lives in [BUILD.md](BUILD.md). The hardware schedule is
the [Hardware](#hardware) list below.

## Cut list

The model is the single source of numeric truth: every render echoes the
complete cut list — board sizes, slit height, depth and pitch, notch
dimensions, the pane's stepped cut dims, the routing pass table per board,
wall-screw positions — to the console (the example in
[Rendering](#rendering) shows how). Trust the echo, not this README: the
defaults are placeholders, and the echo recomputes every number from
whatever you feed it.

## Wall-mounting

The default 1 × 8 tower is taller than its footprint — anchor it. The
`wall_mount` toggle documents a keyhole hanger plate
(_Schrankaufhänger mit Schlüssellochung_, picture-frame style; example:
QUARKZMAN B0F5BCSFS5) on each side board's rear edge:

- The side boards' back notch stops at the shared stop-block line — the
  same block starts the hanger-plate rebate, so the groove's land runs
  continuous and the bit's rounded runout at the notch's end lands
  inside the rebate's cut, never forming a surface. The plate sits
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
  edge; hung, the shelf settles `keyhole_drop` lower).

Free-standing works for squat layouts (e.g. 2 × 4); add rubber feet.

## Building it

### Cutting and routing

- Rip all boards to `depth`; sides to `side_h`, bottom and top to
  `inner_w` — the echo prints the actual lengths.
- Clamp a straight rail and route the back notch on every board: one
  rail-offset pass, `notch_depth` deep, removing exactly `notch_width`
  along the back edge of the inner face. The side boards' pass runs
  against a stop block at `notch_stop`; every other pass runs edge to
  edge.
- Route the slits in the side boards: two stacked passes per slit against
  the rail, full depth from the front edge into the back notch.
- Route the hanger-plate rebate into each side board's rear band: two
  rail passes — the bit's own width plus a shaving pass for the rest of
  the stock — with the plunge depth shared with the pane groove's width,
  running from the notch's own stop block to the top edge (open there):
  one stop-block setting serves both passes.
- Cut the pane with two tools: rip to the wide lower-section width and
  crosscut to overall height on the circular saw — those are the
  precision edges, riding against the side boards' inner faces above the
  step and seating in the notch voids below — then jigsaw the two step
  corners just outside the line: clearance cuts that only need to clear
  the side boards' full-thickness band, no fettling.
- Drill per the documentation: dowel holes and screw through-holes in the
  side boards, keyhole-plate pilot holes in the full-thickness rear band.

### Assembly

1. Glue and screw one side board to the bottom board (screws through the
   side into the board's end; dowels optional). Attach the other side.
2. Screw on the top board.
3. Slide the stepped HDF pane in from behind — before wall-hanging:
   the groove mouths open at the rear edge, so its wide lower section
   rides the continuous rear void forward right up to its step (just
   below the plates), its narrow upper section passes
   between the side boards' inner faces, its top edge tucks into the top
   board's notch, and its front face seats on the lands.
4. Nail the pane onto the notch lands from behind (~16–20 mm brads), all
   round. On the side edges, aim each nail mid-web between the slits —
   the slit bands have no land at the pane's edge range, so a nail aimed
   there passes through into the interior. The top and bottom edges nail
   into the deck boards' lands, which run uninterrupted.
5. Mark the echoed keyhole-center height on each rear band, set the
   keyhole plates into the rebate over the marks, and screw through
   their holes into the solid backing — crowns flush with the back
   plane.
6. Hang the boxes: tilt each box lid-up, hook its lid rim into the slit
   mouth at the front, flatten, and push home; reverse to remove.

### Hardware

- 8 × 4.5 × 60 mm countersunk wood screws (side ↔ deck joints): ø4.5
  clearance holes through the sides, ø3 pilots in the deck boards' end
  faces; glued and optionally doweled, and lightly loaded — the boxes
  hang in the slits, so the load path runs to the hanger plates, not
  through the deck joints. Countersink the heads flush in the sides'
  outer faces; a tapered pilot/countersink bit does the pilot and the
  countersink in one pass where preferred.
- 4 × 2.5–3.5 × 16 mm countersunk screws (plate mounting): the plates'
  ø3.8 holes take any of those shanks, and the ø5 stamped dishes seat
  or nearly seat any of those heads — whatever is at hand works,
  because the mounting heads live inside the wall screws' drive-depth
  standoff, so a touch of proud is harmless.
- 2 × 4 × 40–50 mm countersunk screws with plugs (wall hanging): the
  flush-constrained pair — the ~ø8.5 heads pass the plates' ø9.5 round
  entry, the ø4 shanks ride the 4.5 mm slot, and the ~2 mm seated
  heads nest in the 3 mm emboss pockets with about a millimetre to
  spare, so the whole back bears on the wall; drive depth is the
  adjustment when the wall is not locally flat.
- ~16–20 mm brads for the pane (aim mid-web between the slits), wood
  glue
- Optional 8 × 40 mm fluted beech dowels (side ↔ deck joints)
- 4 × 15 mm screws for rubber feet (free-standing use only)

## Measure before cutting

- [x] Box outer dims including lid and latch overhang — 399 × 303 × 50
      mm confirmed by measurement, in the model.
- [x] Lid-section thickness (`lid_h`) and per-side step (`step`) — measured, in the model
- [x] Wood stock thickness — 18 mm confirmed by measurement, in the model
- [x] Router bit diameter — 16 mm confirmed, in the model
- [x] HDF pane thickness — 3 mm measured, in the model
- [x] Keyhole plate dimensions, by caliper — overall length (as mounted,
      vertical), width, the round entry's widest diameter and its offset
      from the plate's lower end, the screw spacing and shaft diameter:
      measured, in the model. The screw holes sit symmetric about the
      keyhole center — confirmed.
- [x] The keyhole plate is fully measured — outline (stadium), base
      thickness, embossed keyhole region, entry, slot, full height, and
      fastening screws: all in the model.
- [ ] Clearance feel: how much play feels right when sliding a box in

## License

MIT — see [LICENSE](LICENSE).
