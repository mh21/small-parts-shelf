# small-parts-shelf

A parametric wooden rack for small-parts organizer boxes — designed in plain
[OpenSCAD](https://openscad.org) and buildable with a saw, a drill and one
straight router bit.

The reference boxes are the common *Sortimentskasten* style organizers
(reference: the 4-pack sold as Amazon B07CBLPG65, each ca. 399 × 303 × 50 mm).
They have a **stepped cross-section**: the lower ~30 mm of the body is a few
millimetres narrower than the lid section. The shelf exploits that step:

- Boxes lie flat, **lid up**, and slide horizontally into **slits routed
  directly into the side boards** — nothing sits below or between boxes.
- Each slit is slightly taller than the box's lower section and slightly
  deeper than the step: the base sinks in and **rests on the slit's bottom
  cheek**, while the lid shoulder stays clear above the slit.
- A stepped plywood pane closes the rear — seated in **half-thickness back
  notches** below `notch_stop`, riding between the side boards' inner faces
  above — stopping each box at the end of its travel and keeping the
  carcass square.

The layout — columns × rows — is a parameter; the default is a 1 × 8 tower
(two 4-packs stacked), about 44 × 32 × 49 cm. Both side boards fit one
standard 330 mm plank.

**Status:** the model renders the two board kinds (side, bottom, top) with
their routing and drilling documentation. Planned next: the back pane, a box
placeholder with the stepped profile, and an assembly view.

## Parts

| Part | Size (defaults) | Cuts |
| --- | --- | --- |
| Side boards × 2 | 492 × 323 × 18 mm | stopped back notch, 8 slits, joinery + keyhole-plate holes |
| Bottom + top board | 403 × 323 × 18 mm | back notch, end dowel holes, optional anti-tip hole |
| Back pane | stepped: 421 mm wide below `notch_stop`, 403 mm above; 474 mm tall; 4 mm plywood | cut to size with the step; slides in from the front |

### Side boards (`part = "side"`)

One drawing serves both sides: each board is routed on its inner face, and
the second board is simply flipped in use — both physical boards are
identical.

- **Back notch** — half the stock (9 mm) deep, one bit width (16 mm) wide,
  along the back edge of the inner face, stopped at `notch_stop` (455 mm):
  one pass against a stop block — the bit's rounded end hides behind the
  pane's stepped region. Above the stop the rear edge keeps its full 18 mm
  thickness, and that band carries the hanger plate. The pane's wide lower
  section seats in the notch.
- **Slits** — one per row: 31.5 mm tall × 6.5 mm deep, running the full
  depth from the front edge until they merge into the back notch — no
  stopped cuts, no end blocks. Row *k*'s bottom cheek sits at
  `wood + (k − 1) × pitch`, so the lowest box rests directly above the
  bottom board. The slit height exceeds the bit diameter: route each slit
  in **two stacked passes** against a guide rail (~15 mm offset with a
  16 mm bit); the lower pass's floor is the finished bearing cheek.
- **Joinery documentation** (toggles `show_dowels`, `show_screws`) — per
  corner zone (the bottom and top board bands): two ø8 × 20 mm dowel
  holes in the inner face for 8 × 40 mm fluted beech dowels, and two
  ø4.5 mm screw through-holes for the 4.5 × 60–70 mm screws that pull the
  bottom and top boards' ends against the sides. Glue and screws carry the
  joints; the dowels are optional.
- **Wall-mount documentation** (toggle `wall_mount`) — the keyhole hanger
  plate; see [Wall-mounting](#wall-mounting).

### Bottom and top boards (`part = "bottom"`, `part = "top"`)

Purely structural — no box touches them. They span between the side boards
and are screwed (and optionally doweled) in place. The two pieces are
identical: each carries the back notch on its inner face and is simply
flipped at assembly — the bottom board's top face, the top board's bottom
face. Dowel holes in each end face match the side boards' corner zones.
The `anti_tip` toggle adds one ø8 through-hole near the back of the bottom
board for an optional lower wall screw.

## Rendering

Plain OpenSCAD (tested with 2021.01), no libraries:

```console
$ openscad -o side.png -D 'part="side"' --imgsize=1200,900 \
    --viewall --autocenter --projection=p shelf.scad
```

The default `part = "all"` lays out every board side by side — the
orientation view of the full cut set (the top board appears flipped, inner
face up, because the two deck pieces are identical). Switch parts with
`-D 'part="side"'` / `-D 'part="bottom"'` / `-D 'part="top"'`, or edit the
`part` variable in the file / use the customizer; each individual value
renders one part cleanly for inspection and PNG/SVG export. Every render
echoes the derived cut list and the wall-screw positions. For live
editing, run the OpenSCAD GUI beside your editor and enable *Design →
Automatic Reload and Preview*.

The committed images under [`renders/`](renders/) were produced this way.

## Parameters

All values live in the parameter block of `shelf.scad`; every entry marked
*measure* is a placeholder to replace before cutting wood.

| Parameter | Default | Meaning | |
| --- | --- | --- | --- |
| `box` | `[399, 303, 50]` | Lid-section outer dims: width (across shelf) × depth × height | *measure* |
| `lower_h` | `30` | Height of the narrower lower box section | *measure* |
| `step` | `2.5` | How much narrower the lower section is, per side | *measure* |
| `columns`, `rows` | `1`, `8` | Layout: boxes per level × levels | choose |
| `col_gap` | `2` | Gap between box columns | choose |
| `wood` | `18` | Side/bottom/top stock thickness | *measure* |
| `plywood` | `4` | Back pane thickness (3–6 works) | *measure* |
| `bit_d` | `16` | Straight router bit diameter; also sets the back-notch width | *measure* |
| `side_clear` | `2` | Play between box and side boards, per side | tune |
| `vert_clear` | `7` | Vertical gap above each box | tune |
| `front_recess` | `4` | Box front sits this far behind the carcass front | tune |
| `wall_mount` | `true` | Keyhole-plate wall-mount documentation on/off | choose |
| `anti_tip` | `false` | Lower wall-screw through-hole in the bottom board | choose |
| `show_dowels`, `show_screws` | `true` | Joinery hole documentation on/off | choose |
| `plate_len` … `plate_z` | see file | Keyhole hanger plate dims and keyhole height | *measure* |

## Derived dimensions

The model computes and echoes these on every render. With the defaults:

- Slit: 31.5 mm tall × 6.5 mm deep, 57 mm level pitch, first bottom cheek
  at Z = 18 mm
- Back notch: 9 mm deep × 16 mm wide, side boards stopped at Z = 455 mm —
  the full-thickness rear band above carries the hanger plate
- Carcass: 439 × 323 × 492 mm
- Side boards: 2 × (492 × 323 × 18) mm; bottom and top boards:
  2 × (403 × 323 × 18) mm
- Wall screws: 421 mm apart, keyhole centers 472 mm above the bottom edge

## Wall-mounting

The default 1 × 8 tower is taller than its footprint — anchor it. The
`wall_mount` toggle documents a keyhole hanger plate
(*Schrankaufhänger mit Schlüssellochung*, picture-frame style; example:
QUARKZMAN B0F5BCSFS5) on each side board's rear edge:

- The side boards' back notch stops at `notch_stop`; above it each rear
  edge keeps its full 18 mm thickness. The plate screws flat onto that
  band, centered across the thickness — a full-width landing with solid
  long grain behind both fastening screws.
- The keyhole center sits `plate_z` below the top edge, in the
  full-thickness band above the topmost slit, round entry up and the slot
  below.
- Hang the carcass on two wall screws in plugs: their heads stand off far
  enough for the plates' round holes to pass over them, then the carcass
  drops so the heads slide down the slots. The shelf lifts straight off
  again for moving.
- Mark the wall from the echoed positions: the model prints the screw
  spacing (421 mm with the defaults) and the keyhole-center height
  (`side_h − plate_z` above the bottom edge; after dropping onto the
  heads, they settle `keyhole_drop` lower).
- `anti_tip = true` adds one ø8 through-hole in the bottom board's solid
  region near the back for an optional lower wall screw.

Free-standing works for squat layouts (e.g. 2 × 4); add rubber feet.

## Building it

### Cutting and routing

- Rip all boards to `depth` (323 mm); sides to `side_h` (492 mm), bottom
  and top to `inner_w` (403 mm).
- Clamp a straight rail and route the back notch on every board: one pass,
  half the stock deep, one bit wide, along the back edge of the inner
  face. The side boards' pass runs against a stop block at `notch_stop`;
  every other pass runs edge to edge.
- Route the slits in the side boards: two stacked passes per slit against
  the rail, full depth from the front edge into the back notch.
- Drill per the documentation: ø8 × 20 mm dowel holes, ø4.5 mm screw
  through-holes in the side boards, keyhole-plate pilot holes in the rear
  strips.

### Assembly

1. Glue and screw one side board to the bottom board (screws through the
   side into the board's end; dowels optional). Attach the other side.
2. Screw on the top board.
3. Slide the stepped plywood pane in from the front: its wide lower section
   rides the side-board notches, its top edge enters the top board's
   notch, and its narrow upper section slides between the side boards'
   inner faces.
4. Nail the pane onto the notch lands from behind (~16–20 mm brads), all
   round.
5. Screw the keyhole plates onto the side boards' full-thickness rear band.
6. Slide the boxes in.

### Hardware

- 8 × 4.5 × 60–70 mm screws (side-to-deck-board joints)
- Optional 8 × 40 mm fluted beech dowels
- ~16–20 mm brads for the pane, wood glue
- 2 × keyhole hanger plates with ø3 fastening screws, 2 wall screws with
  plugs
- Optional anti-tip screw; rubber feet for free-standing use

## Measure before cutting

- [ ] Box outer dims including lid and latch overhang — measure the lid
  section at its widest; latches often protrude a few mm past the body
- [ ] Lower-section height (`lower_h`) and per-side step (`step`)
- [ ] Actual wood thickness of the bought boards (nominal 18 mm is often
  18.0–18.7 mm)
- [ ] Router bit diameter
- [ ] Plywood thickness
- [ ] Keyhole plate dimensions — length, width, thickness, hole and slot
  sizes, screw positions; replace the placeholder block in `shelf.scad`
- [ ] Clearance feel: how much play feels right when sliding a box in

## License

MIT — see [LICENSE](LICENSE).
