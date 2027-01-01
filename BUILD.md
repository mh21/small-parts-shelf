# Building the shelf

The model is the single source of numbers. Every measurement in this
guide lives in two places: the cut list `make echo` prints, and the
shop drawings under `drawings/` (regenerate with `make echo` and
`make drawings`). This guide gives the order and the method.

Print each drawing at 100% scale — never fit-to-page; tile the tall
sheets and tape them — and lay the board on the printout to verify
feature positions before moving to the next step. Each drawing states
its measurement frame in a conventions line under the title: heights
from the bottom edge, depths from the back edge, and so on — every
dimension line has exactly one thing it can mean.

## Stock

Two 1200 × 300 × 18 mm planks — the measured stock: 18 mm thick, 300 mm
wide — cover the carcass at the default height: nest both side boards
into one along its length (the stock's width is the board depth —
crosscut only, one kerf between the boards), and both deck boards into
the other. The tower grows with rows — set your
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
  adjustment when the wall is not locally flat. The pair carries the
  whole shelf: up to ~24 kg loaded plus a permanent ~40 N per side of
  keyhole tension, because the load hangs well in front of the wall.
  Solid masonry, concrete, brick, or a stud holds this with margin;
  hollow drywall needs heavy-duty anchors rated for the load —
  generic plugs hold a fraction of it, and the tension pulls them
  out.
- ~16–20 mm brads for the pane, wood glue
- Optional 8 × 40 mm fluted beech dowels (side ↔ deck joints)
- 4 × 15 mm screws for rubber feet (free-standing use only)

## Side board — make two from one plank

The two side boards are a mirrored pair, not identical pieces: the
slits are referenced to the bottom edge and the rebate to the top, so
board 2 is routed to the same pattern end-for-end and flipped
belly-over at install (see **Board 2** below). Work from `side.svg`
(the routed inner face) and `side-rear.svg` (the rear band).

1. **Crosscut** to the echoed depth and height — the stock's width is
   the depth; rip first only if your stock runs wider.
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
   notch cut changes nothing. The rebate's plunge depth and the back
   notch's rail offset both measure 3 mm at the defaults — a
   coincidence of the pane's thickness matching the plate's emboss
   depth, not one shared machine setting: a plunge stop for the
   rebate, a fence offset for the notch.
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

**Board 2 — the mirror.** The second board routes the same pattern
end-for-end: every height on both sheets is measured from the top
edge instead of the bottom — the same numbers from the opposite edge.
The first slit's cheek sits the echoed first-cheek height below the
top edge, each next cheek one pitch lower; the rebate's stop line
sits the echoed start height below the top edge and the rebate runs
down to the bottom edge, open there; the plate pilots read the same,
so the pair swaps ends. The back notch (full height, back edge) and
the joinery (both corner bands, symmetric fractions) route exactly as
on board 1. Mark the routed face of each board as you finish it —
board 1 routed as drawn is R, board 2 routed end-for-end is L — and
at install flip board L belly-over: routed face inward, back edge at
the back, the edge its heights were measured from at the bottom, the
rebate band ending up at the top like board 1's. The 1:1 check reads
the same on both boards: lay each on the print with its measuring
edge (the bottom edge on board 1, the top edge on board 2) at the
print's bottom edge.

## Deck board — make two, identical

Both deck boards carry the same cuts; the pieces flip in use, so the
notch lands on the bottom board's top face and the top board's bottom
face from one setup. Work from `deck.svg`.

1. **Crosscut** to the echoed depth and length — the stock's width is
   the depth; rip first only if your stock runs wider.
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
3. **Seat it from behind before wall-hanging**: dry-fit the pane in
   the routed grooves first, before the carcass is assembled — the
   fit is exact (zero clearance), and a bind must surface while the
   boards are still on the bench, not after glue-up when the fix is
   re-routing finished boards. Then bring it in through the open
   space behind the carcass, align, and seat it — the wide edges
   enter the grooves' mouths in the final millimetres, the narrow
   upper section passes between the sides, the top edge tucks into
   the top board's notch, and the front face lands on the lands.
   Tap home gently; if it binds, `notch_width_clear` is the one-line
   adjustment. HDF swells in-plane with humidity — around 0.2% at
   the seasonal extreme, ~0.8 mm across the pane's width — which
   exceeds the `pane_side_clear` at the groove floors: a swollen
   pane bottoms on the floors and crowns a millimetre toward the
   boxes, cosmetic and harmless, but a build in a humid space can
   bump `pane_side_clear` so the pane clears the floors year-round.
4. **Nail from behind, all round** — brads through the pane into the
   lands. On the side edges aim each brad mid-web between the slits:
   the slit bands have no land at the pane's edge range, so a brad
   aimed there passes through into the interior; the side drawing's
   dashed slit lines mark the void rows. One brad per land segment:
   the segments run from the pane's bottom edge to the first cheek,
   between each slit's ceiling and the next cheek (the echoed slit
   line bounds them), and from the second-top slit's ceiling to the
   rebate's start line — at the defaults their midpoints sit 21.5,
   83, 140, 197, 254, 311, 368 and 419 mm above the pane's bottom
   edge, eight brads per side. The top and bottom edges nail into the
   deck boards' lands, which run uninterrupted: three brads per edge
   at even spacing (~128 mm apart at the defaults — a bench default,
   not a model number), the bottom row about 4 mm above the pane's
   bottom edge, the top row about 4 mm below its top edge.
5. **1:1 check** against `pane.svg`.

## Hanging the plates

1. Mark the echoed keyhole-center height on each rear band — the
   conventions line's datum: from the bottom edge.
2. Set each plate into the rebate over its mark, entry over the mark,
   and screw through the plate's holes into the drilled pilots; the
   plate holes' stamped dishes seat the countersunk heads.
3. Hang on two wall screws per the README's wall-mounting section: the
   flush-constrained pair, driven near-flush so the whole back bears
   on the wall. Mark both screws from one datum — the centerline plus
   the echoed spacing — not one from each end: the ø9.5 entries
   passing ~ø8.5 heads leave ±0.5 mm of lateral registration per
   screw, so the pair must land within ±0.5 mm of the echoed spacing.
   The hung shelf settles the echoed `keyhole_drop` lower; when the
   shelf must land at a target height, mark the screws that much
   higher.

## Assembly order

1. Glue and screw one side board to the bottom board; attach the
   other side — board R goes in as routed, board L flipped
   belly-over (see the side-board walkthrough). Dowels optional.
2. Screw on the top board.
3. Seat the pane from behind and nail all round.
4. Screw the keyhole plates into the rebate.
5. Hang the boxes: tilt each box lid-up, hook its lid rim into the
   slit mouth at the front, flatten, and push home; reverse to
   remove. Seated against the pane, each box stands 6 mm proud of the
   carcass face — the measured stock is 300 wide against the boxes'
   306 of depth behind their fronts; `make echo` prints the exact
   figure. The tilt entry keeps its margin over the proud front
   below: a 20° front-down overshoot at the mouth still leaves 3 mm
   of the 7 mm inter-box gap.
