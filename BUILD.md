# Building the shelf

The model is the single source of numbers. Every measurement in this
guide lives in two places: the cut list any render echoes to the console,
and the shop drawings under `renders/` (regenerate both with
`make renders svg`). This guide gives the order and the method.

Print each drawing at 100% scale — never fit-to-page; tile the tall
sheets and tape them — and lay the board on the printout to verify
feature positions before moving to the next step. Each drawing states
its measurement frame in a conventions line under the title: heights
from the bottom edge, depths from the back edge, and so on — every
dimension line has exactly one thing it can mean.

## Stock

Two standard 1200 × 330 × 18 mm pine planks cover the carcass at the
default height: nest both side boards into one plank along its length
(rip to depth first, then crosscut, one kerf between the boards), and
both deck boards into the other. The tower grows with rows — set your
row count, read the echoed board lengths, and check them against the
plank before buying; add a plank when the sides do not nest. The
pane is one HDF cut: a small sheet or an offcut larger than its echoed
footprint.

Every cut eats its kerf: nest parts with a kerf's width between them
and make the longest cuts first, so a shortfall shows up before the
short pieces are committed.

### Hardware

- 8 × 4.5 × 60 mm countersunk wood screws (side ↔ deck joints): ø4.5
  clearance holes through the sides, ø3 pilots in the deck boards' end
  faces; glued and optionally doweled, and lightly loaded — the boxes
  hang in the slits, so the load path runs to the hanger plates, not
  through the deck joints. Countersink the heads flush in the sides'
  outer faces; a tapered pilot/countersink bit does the pilot and the
  countersink in one pass where preferred.
- 4 × 2.5–3.5 × 16 mm countersunk screws (plate mounting): the plates'
  ø3.8 bores take any of those shanks, and the ø5 stamped dishes in
  the flat base seat the heads at the base's back plane — recessed
  behind the crown's wall-bearing plane, fully inside the wall
  screws' drive-depth standoff, so whatever is at hand works.
- 2 × 4 × 40–50 mm countersunk screws with plugs (wall hanging): the
  flush-constrained pair — the ~ø8.5 heads pass the plates' ø9.5 round
  entry, the ø4 shanks ride the 4.5 mm slot, and the ~2 mm seated
  heads nest in the 3 mm emboss pockets with about a millimetre to
  spare, so the whole back bears on the wall; drive depth is the
  adjustment when the wall is not locally flat.
- ~16–20 mm brads for the pane, wood glue
- Optional 8 × 40 mm fluted beech dowels (side ↔ deck joints)
- 4 × 15 mm screws for rubber feet (free-standing use only)

## Side board — make two from one plank

Both side boards are identical: routed on the inner face, flipped in
use. Work from `side-drawing.svg` (the routed inner face) and
`side-rear-drawing.svg` (the rear band).

1. **Rip and crosscut** to the echoed depth and height.
2. **Back notch** — one rail-offset pass along the back edge of the
   inner face: set the rail so the bit removes exactly the echoed
   notch width from the edge, plunge to the echoed depth, and run
   edge to edge, top to bottom — no stop block.
3. **Hanger-plate rebate** — two rail passes across the full stock
   width from its stop block to the top edge (open there): the bit's
   own width first, then a shaving pass for the remainder. The stop
   block is the design's only one, and its start line is real: below
   it the pane's wide section needs its groove walls intact, and above
   it the rebate already removes the groove's strip, so the full-height
   notch cut changes nothing. The plunge depth shares its router
   setting with the pane groove's width.
4. **Slits** — two stacked passes per row against the rail, full depth
   from the front edge into the back notch: the lower pass's floor is
   the bearing cheek, the upper pass offset by the echoed two-pass
   offset. Mark each row from the first cheek at the echoed pitch.
5. **Joinery** — drill per the drawing's callouts: the dowel holes and
   the screw clearance holes at the corner bands, positions read off
   the conventions line (depths from the back edge, heights from the
   bottom edge). The through-holes are clearance — the pilots live in
   the deck boards.
6. **Plate pilots** — drill into the rebate floor's backing at the
   rear drawing's two marked centers: each height from the board's
   edges (the conventions line's datum), the pair straddling the top
   slit's opening on the stock's thickness centerline; the callout
   gives diameter and depth.
7. **1:1 check** — lay the board on the printed side drawing: every
   slit, the notch, the rebate, and each hole center should fall on
   its printed line. Check the rear band against the rear drawing.

## Deck board — make two, identical

Both deck boards carry the same cuts; the pieces flip in use, so the
notch lands on the bottom board's top face and the top board's bottom
face from one setup. Work from `deck-drawing.svg`.

1. **Rip and crosscut** to the echoed depth and length.
2. **Back notch** — one rail-offset pass, edge to edge, on the inner
   face.
3. **End faces** — drill per the callouts: the dowel holes and the
   screw pilots at their depths, positions from the back edge (the
   conventions line). The pilots are the receiving half of the screwed
   joints — clearance lives in the side boards, so keep them distinct
   from the larger dowel holes.
4. **1:1 check.**

## Back pane — one HDF cut

1. **Rip to the wide lower-section width and crosscut to the overall
   height** on the circular saw — those are the precision edges: the
   ones that seat in the grooves and clear the sides' inner faces.
2. **Jigsaw the two step corners** just outside the line — clearance
   cuts only, no routing.
3. **Seat it from behind before wall-hanging**: bring it in through
   the open space behind the carcass, align, and seat it — the wide
   edges enter the grooves' mouths in the final millimetres, the
   narrow upper section passes between the sides, the top edge tucks
   into the top board's notch, and the front face lands on the lands.
   The fit is exact (zero clearance): tap home gently; if it binds,
   `notch_width_clear` is the one-line adjustment.
4. **Nail from behind, all round** — brads through the pane into the
   lands. On the side edges aim each brad mid-web between the slits:
   the slit bands have no land at the pane's edge range, so a brad
   aimed there passes through into the interior; the drawing's dashed
   bands mark the voids. The top and bottom edges nail into the deck
   boards' lands, which run uninterrupted.
5. **1:1 check** against `pane-drawing.svg`.

## Hanging the plates

1. Mark the echoed keyhole-center height on each rear band — the
   conventions line's datum: from the bottom edge.
2. Set each plate into the rebate over its mark, entry over the mark,
   and screw through the plate's holes into the drilled pilots; the
   plate holes' stamped dishes seat the countersunk heads.
3. Hang on two wall screws per the README's wall-mounting section: the
   flush-constrained pair, driven near-flush so the whole back bears
   on the wall.

## Assembly order

1. Glue and screw one side board to the bottom board; attach the
   other side. Dowels optional.
2. Screw on the top board.
3. Seat the pane from behind and nail all round.
4. Screw the keyhole plates into their rebate pockets.
5. Hang the boxes: tilt each box lid-up, hook its lid rim into the
   slit mouth at the front, flatten, and push home; reverse to
   remove.
