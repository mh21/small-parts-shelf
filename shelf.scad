// small-parts-shelf — a parametric rack for small-parts organizer boxes
//
// HISTORIC REFERENCE: this OpenSCAD file is the model's first
// implementation. The project now lives in the Python + build123d
// model (shelf/); this file is kept as the port's reference and is
// not part of any build or test — nothing runs it.
//
// The boxes (Sortimentskasten style, ca. 399 x 303 x 50 mm) have a stepped
// cross-section: the lower section (height `lower_h`) is narrower than the
// lid section by `step` per side. They lie flat, lid up, and hang in slits
// routed directly into the side boards' inner faces: the compartment
// opening sits between the two section widths, each slit houses the wide
// lid section (its shoulder rides the slit's bottom cheek, the rim
// overlapping the groove), the narrow base hangs between the sides, and
// nothing sits below or between boxes. Boxes enter by tilt: hook the lid
// rim into the slit mouth at the front, flatten, push home; reverse to
// remove. A pane_t pane closes the rear, stops the boxes and
// stiffens the carcass: its wide section rides the continuous rear
// void — one groove running edge to edge, deepened to the full stock
// width by the rebate above its start line — stepping narrow just
// below the plates, and slides in from behind through the groove
// mouths at the rear edge once the top board is on.
//
// One straight router bit cuts all the routing: the back notches are
// single rail-offset passes removing exactly notch_width, edge to edge
// top to bottom; each slit is two stacked passes against a guide rail
// (the bit diameter is smaller than the slit height); the hanger-plate
// rebate is two rail passes across the full stock width — the bit plus
// a shaving pass — plunged to one depth with the pane groove, starting
// at a stop block and running open off the top edge. That stop block
// is the design's only one: below its line the pane's wide section
// needs its groove walls intact, and above it the rebate already
// removes the groove's strip, so running the groove full height
// changes nothing — the final solid is identical, proven by the
// Python suite's symmetric-difference test. The pane is sawn, not
// routed — its cutting sequence is in the echoed routing table.
//
// Top-level `part` selector picks the render target (override with
// -D 'part="..."'). The default "all" unfolds the carcass into its
// paper-box net for orientation; the individual values render one part
// cleanly for inspection and PNG/SVG export:
//   "all"    the carcass unfolded paper-box-style into one flat layout:
//            side, bottom, side, top in ring order plus the pane behind
//            the bottom board — every routed face up
//   "side"   one side board — routed on the inner face; one drawing serves
//            both sides, the second board is simply flipped in use
//   "bottom" bottom board — spans between the sides, back notch on its
//            top face (the face toward the boxes)
//   "top"    top board — same board with the back notch on its bottom face
//   "pane"   the back pane — flat, front face up, stepped outline
//   "assembly"  the carcass assembled with boxes, pane and hanger plates
//            in position; the exploded toggle spreads the parts along
//            their assembly paths
//   "-drawing" suffixes render true-scale 2D shop drawings (SVG): the
//            side board's inner and rear faces, the deck board, and the
//            pane — line-work with parametric dimensions (show_dims)
//
// Axis conventions (each part in its own frame):
//   side board   X: thickness, inner face at X = 0, +X outward through the
//                board; Y: depth, back edge at Y = 0, +Y toward the front;
//                Z: height, lower edge at Z = 0.
//   deck boards  X: width; Y: depth, back edge at Y = 0; Z: thickness,
//                bottom-board orientation (top face = the inner face).
//   pane         X: width; Y: height from the bottom edge; Z: thickness
//                (the Z = pane_t face is the front, toward the boxes).
//   assembly     the carcass frame: X across the width (the sides' inner
//                faces at 0 and inner_w), Y depth with the back at 0,
//                Z height.
//
// The joinery holes and the keyhole hanger plate are
// documentation of drilling and hardware positions, toggleable so the pure
// routed part can be rendered. Flat material colors (wood-tone boards,
// ply-tone pane, metal plates, placeholder boxes) are hints for the
// preview renders; CGAL --render and STL export ignore them.
//
// Every measured value below is a placeholder to be replaced with real
// measurements of your boxes, stock, bit and hanger plates before cutting.

/* Box — replace with measured values before cutting */
box        = [399, 303, 50];  // caliper: outer dims including lid and latch overhang (measured): width (across shelf) x depth x height
lid_h      = 22;              // caliper: the top/lid section's thickness (measured)
step       = 8;               // caliper: the base section's width reduction per side (measured)

/* Layout — single column by construction: a second column would need a
   partition board carrying grooves on both faces, and twice the groove
   depth exceeds the stock thickness, leaving nothing. */
rows       = 8;                // shelf levels; the tower scales vertically
notch_depth = 9;              // back-notch depth into the board thickness; sized at 9 to match the plate's centered line — one offset number on the back view; the pane's nailing land is this wide
slit_depth  = 9;              // groove depth into the board thickness; equals notch_depth by default — one plunge setting for every groove
merge_margin = 2;              // the rebate's start line clears the neighboring slit lines by this
rebate_clear = 2;              // the rebate starts this far below the plate's bottom edge

/* Material and tooling */
wood       = 18;              // caliper: side/bottom/top stock thickness — measured
pane_t     = 3;               // caliper: HDF pane thickness — measured
bit_d      = 16;              // caliper: straight router bit diameter — measured; sets the slit two-pass offset

/* Clearances */
vert_clear = 7;               // vertical gap above each box's lid, under the next box's hanging base
front_recess = 4;             // box front sits this far behind the carcass front
base_side_clear = 1;          // play between each box's hanging base and the side boards' inner faces, per side
slit_top_clear = 1.5;         // play above the lid section inside its slit
pane_side_clear = 0.5;        // pane side play, per side: lower edges stop short of the groove floors, upper section clears the sides
pane_plate_clear = 2;         // pane step clears the hanger plate's bottom edge by this, riding the continuous land up to it
notch_width_clear = 0;        // zero clearance by the user's call: the pane fills its groove exactly, back face flush with the wood's back plane — bump if the HDF binds on entry

/* Toggles */
wall_mount = true;            // keyhole-plate wall-mount documentation
show_dowels = true;           // dowel-hole documentation
show_screws = true;           // screw through-hole documentation
show_labels = true;           // panel labels in the "all" net view
exploded  = false;            // "assembly" view: spread the parts along their assembly paths
show_pane = true;             // "assembly" view: hide the pane to see the boxes through the carcass
show_dims = true;             // shop-drawing views: dimension annotations

/* Shop-drawing style: pure line-work — the SVG export unions the
   top-level geometry, so nothing is filled and every element keeps a
   small junction gap, keeping each contour's coordinates exact. */
dim_line_w = 0.35;            // dimension and extension line weight
dim_arrow_l = 4;              // arrowhead length
dim_arrow_w = 1.2;            // arrowhead width
dim_text_gap = 1.5;           // label clearance from the dimension line
dim_text_size = 10;           // label text height
dim_ink_top = 0.97;           // measured: label ink rises this multiple of dim_text_size above its baseline anchor
dim_ink_bottom = 0.014;       // measured: ink dips this multiple below the anchor (digit baseline overshoot)
leader_ink_gap = 0.75;        // a leader label's baseline rides this far above its shoulder, clearing the measured ink dip (the ø glyph dips deepest)
draw_w_feature = 0.6;         // feature line weight (cut edges)
draw_w_outline = 1.0;         // board outline line weight
draw_gap = 0.3;               // junction gap between drawn elements

/* Keyhole hanger plate — measured values */
plate_len  = 45;   // caliper: overall plate length as mounted (vertical) — measured
plate_w    = 16;   // caliper: overall plate width — measured
plate_t    = 1;   // caliper: the plate's base thickness — measured
plate_emboss = 3; // caliper: total thickness at the embossed keyhole region — measured (a 2 mm raised pocket)
keyhole_d  = 9.5;  // caliper: the round entry's widest diameter — measured
keyhole_off = 19;  // caliper: the round entry's center from the plate's lower end — measured (the keyhole sits off-center)
keyhole_slot_w = 4.5; // caliper: the narrow slot's width — measured
keyhole_total = 18; // caliper: the keyhole opening's full height, entry bottom to slot apex — measured
plate_screw_d  = 3.8; // caliper: fastening-screw hole diameter — measured
csk_d = 5;                // caliper: the screw holes' countersink mouth at the crown's back face — measured; the cone angle is assumed 90°
plate_screw_pilot_d = 2.5;  // pilot into the band behind each plate hole: the softwood rule at the mid-range shank of the 2.5-3.5 csk screws
plate_pilot_depth = 12;     // the pilot's depth into the band, measured from the rebate floor where the plate's base seats
screw_web_margin = 2;  // the plate screws' rims clear the top slit's cheek and ceiling by this
plate_screw_spacing = 34;  // caliper: the screw pair's spacing — ø3.8 holes symmetric about the plate's midpoint (confirmed), at 5.5 and 39.5 mm from the lower end; the keyhole center sits 3.5 mm below the pair's midpoint

/* Part selector: "all", "side", "bottom", "top", "pane" or "assembly" */
part = "all";
net_gap = 25;                // "all" net view: presentation gap between adjacent boards

$fn = 32;

/* Joinery hardware (documented hole sizes) */
dowel_d     = 8;    // fluted beech dowels 8 x 40
dowel_cover = 4;    // wood remaining over a side board's dowel hole
dowel_depth_side = 14;  // the side board's dowel half: its stock thickness bounds it (wood minus the cover)
dowel_depth_deck = 26;  // the deck board's dowel half: the rest of the 40 mm dowel — the board's length doesn't bound it
screw_d     = 4.5;  // 4.5 x 60 countersunk screws, through the sides into the deck pilots
screw_pilot_d = 3;  // receiving-board pilot for the 4.5 screws: ~65% of the shank (the softwood rule)
screw_pilot_depth = 35;  // pilot depth into each deck-board end face

/* Joinery layout, fractions of the board depth */
dowel_yf = [0.30, 0.70];  // dowel holes per corner zone
screw_yf = [0.15, 0.85];  // screw through-holes per corner zone

/* Derived values */
base_w      = box.x - 2 * step;     // the box's narrow lower section
lower_h     = box.z - lid_h;        // the base section's height (box.z pending measurement)
keyhole_drop = keyhole_total - keyhole_d / 2;  // slot apex above the entry center; derives from the measured total
inner_w     = base_w + 2 * base_side_clear;
lid_overlap = (box.x - inner_w) / 2;  // lid rims overlap the grooves
slit_h      = lid_h + slit_top_clear;  // slit houses the lid section
notch_width = pane_t + notch_width_clear;  // back notch width: the pane fills it exactly, flush with the back plane
pitch       = box.z + vert_clear;   // vertical level pitch
base_hang_clear = vert_clear;  // the tilt-entry clearance under every hanging base, uniform with the inter-box gap
cheek_1     = wood + lower_h + base_hang_clear;  // first slit's cheek: clears the bottom board by the hanging base
side_h      = wood + (cheek_1 - wood) + (rows - 1) * pitch
              + (box.z - lower_h) + vert_clear + wood;  // the gap above the top box equals the inter-box clearance
depth       = notch_width + box.y + front_recess;
plate_x     = wood / 2;                  // plate center: centered across the rear edge thickness
plate_center = cheek_1 + (rows - 1) * pitch + slit_h / 2;  // the plate straddles the top slit, centered on it
plate_bottom = plate_center - plate_len / 2;  // the plate's lower edge
keyhole_z   = plate_bottom + keyhole_off;     // keyhole center height (the keyhole sits off-center)
pad_mid = keyhole_z + (keyhole_drop - keyhole_d / 2) / 2;  // the crown's footprint centers on the keyhole's span
pad_half = (keyhole_total - 2) / 2 + 4;  // the crown's half-height: the keyhole square plus the corner offset
rebate_bottom = plate_bottom - rebate_clear;  // the rebate's stop-block line (the design's only stop block): below the plate, in the top web
pane_bottom = wood - notch_depth + 1;    // pane bottom edge: 1 mm above the bottom board's land
pane_top    = side_h - wood + notch_depth - 1.5;  // pane top edge: 1.5 mm below the top board's land
pane_step   = plate_bottom - pane_plate_clear;  // pane step: clears the plate's bottom edge, riding the continuous land up to it

/* Sanity guards */
assert(base_w < inner_w && inner_w < box.x,
    str("inner_w (", inner_w, ") must sit between the base width (", base_w,
        ") and the lid span"));
assert(slit_h < pitch,
    str("slit_h (", slit_h, ") must be below the level pitch (", pitch, ")"));
assert(slit_depth >= lid_overlap + 1.5,
    str("slit_depth (", slit_depth, ") must exceed the lid overlap (",
        lid_overlap, ") by at least 1.5 — the bearing strip under the",
        " shoulder; deepen the slit or narrow the opening (base_side_clear)"));
assert(slit_depth >= lid_overlap + base_side_clear,
    str("slit_depth (", slit_depth, ") must keep the grooves looser than",
        " the base (lid overlap ", lid_overlap, " + base_side_clear ",
        base_side_clear, ") — otherwise the grooves bind first and the",
        " tilt entry over-constrains; grow slit_depth or shrink",
        " base_side_clear"));
// Back entry: the pane's edges pass every slit band, so each must be void at least as deep as they reach.
assert(slit_depth >= notch_depth - pane_side_clear,
    str("slit_depth (", slit_depth, ") must stay at least the pane's edge",
        " reach (notch_depth ", notch_depth, " - pane_side_clear ",
        pane_side_clear, ") — the pane's back-entry slide passes every",
        " slit band and jams on any shallower one; raise slit_depth or",
        " reduce pane_side_clear"));
assert(slit_depth <= notch_depth,
    str("slit_depth (", slit_depth, ") must not exceed notch_depth (",
        notch_depth, ") — the slits merge into the back notch;",
        " equal depths give one plunge setting for every groove"));
assert(notch_depth >= 5,
    str("notch_depth (", notch_depth,
        ") must give the pane a nailing land at least 5 wide"));
assert(wood - notch_depth >= 5,
    str("the rear rim (", wood - notch_depth,
        " thick) must stay sound — shrink notch_depth or use thicker stock"));
assert(dowel_depth_side <= wood - dowel_cover,
    str("the side board's dowel depth (", dowel_depth_side,
        ") must leave ", dowel_cover, " of the ", wood,
        " stock over the hole — deepen the deck half instead"));
assert(plate_bottom + plate_len <= side_h - 5,
    str("the plate's top (", plate_bottom + plate_len,
        ") must stay 5 mm below the board top (", side_h,
        ") — the plate centers on the top slit, so use a shorter plate"));
assert(plate_w <= wood,
    str("plate_w (", plate_w, ") must fit the full stock thickness (", wood, ")"));
assert(plate_w / 2 - (plate_screw_spacing / 2 - (plate_len - plate_w) / 2)
        >= plate_screw_d / 2 + 1,
    str("the screw rims must stay inside the stadium outline with margin",
        " — the screws sit ", plate_screw_spacing / 2 - (plate_len - plate_w) / 2,
        " mm into the end caps; narrow the spacing, widen the plate, or",
        " use a shorter plate"));
assert(plate_emboss >= notch_width,
    str("the rebate (", plate_emboss, " deep) must swallow the groove's",
        " full width (", notch_width, ") — the groove runs edge to edge",
        " and the rebate, cut from its stop line at the same depth",
        " setting, already removes the groove's strip above it, keeping",
        " the final solid identical; use a flatter plate or narrow the",
        " groove"));
assert(plate_emboss > plate_t,
    str("the emboss (", plate_emboss, ") must exceed the base thickness (",
        plate_t, ") — the crown is their difference"));
assert(wood - plate_emboss >= 15,
    str("the rebate (", plate_emboss, " deep) must leave 15 of the ", wood,
        " stock under its floor — use a flatter plate or thicker stock"));
assert(bit_d <= wood,
    str("the rebate's rail passes need the bit within the stock width:",
        " bit_d (", bit_d, ") must not exceed wood (", wood,
        ") — the pass table's shaving pass would go negative"));
assert(screw_pilot_d <= screw_d,
    str("the receiving-board pilot (", screw_pilot_d,
        ") must not exceed the screw shank (", screw_d,
        ") — a pilot is smaller than its screw; see the softwood rule"));
assert(2 * screw_pilot_depth < inner_w,
    str("the end-face pilots (", screw_pilot_depth,
        " deep each) must stay apart in a ", inner_w, "-long board"));
assert(plate_screw_pilot_d <= plate_screw_d,
    str("the band pilot (", plate_screw_pilot_d,
        ") must not exceed the plate's screw hole (", plate_screw_d,
        ") — a pilot is smaller than its screw"));
assert(csk_d > plate_screw_d,
    str("the countersink mouth (", csk_d,
        ") must exceed the bore (", plate_screw_d, ")"));
assert((csk_d - plate_screw_d) / 2 <= plate_t,
    str("the countersink dish (", (csk_d - plate_screw_d) / 2,
        " deep) must bottom inside the flat base (", plate_t,
        " thick) — shrink the dish or thicken the base"));
assert(plate_bottom + plate_len / 2 + plate_screw_spacing / 2
        - csk_d / 2 >= pad_mid + pad_half + 1,
    str("the upper dish must sit clear of the crown: its near edge (",
        plate_bottom + plate_len / 2 + plate_screw_spacing / 2 - csk_d / 2,
        ") must top the pad's reach (", pad_mid + pad_half,
        ") plus 1 — shrink the crown or narrow the spacing"));
assert(pad_mid - pad_half - 1
        >= plate_bottom + plate_len / 2 - plate_screw_spacing / 2
        + csk_d / 2,
    str("the lower dish must sit clear of the crown: the pad's reach (",
        pad_mid - pad_half, ") plus 1 must clear the dish's near edge (",
        plate_bottom + plate_len / 2 - plate_screw_spacing / 2 + csk_d / 2,
        ") — shrink the crown or narrow the spacing"));
assert(plate_bottom + 1 <= pad_mid - pad_half
        && pad_mid + pad_half <= plate_bottom + plate_len - 1,
    str("the crown must fit inside the plate: its footprint (",
        pad_mid - pad_half, "..", pad_mid + pad_half,
        ") must stay within the plate's span — grow the plate or",
        " shrink the crown"));
assert(plate_screw_spacing / 2 - plate_screw_d / 2 - screw_web_margin
        >= slit_h / 2,
    str("the plate screws must straddle the top slit with ",
        screw_web_margin, " of rim clearance in the webs: spacing/2 (",
        plate_screw_spacing / 2, ") minus the rim (", plate_screw_d / 2,
        ") and the margin must reach slit_h/2 (", slit_h / 2,
        ") — narrow the spacing or the slit"));
assert(plate_bottom >= rebate_bottom,
    str("the plate's bottom edge (", plate_bottom,
        ") must sit at or above the rebate's start (", rebate_bottom,
        ") so the whole plate rides the rebate — restore the start-line",
        " derivation (rebate_bottom = plate_bottom - rebate_clear)"));
assert(rebate_bottom >= cheek_1 + (rows - 2) * pitch + slit_h + merge_margin,
    str("the rebate's start (", rebate_bottom,
        ") must clear the second-top slit's ceiling (",
        cheek_1 + (rows - 2) * pitch + slit_h, ") plus ", merge_margin,
        " so the stop-block line sits in solid web — use a shorter",
        " plate"));
assert(rebate_bottom + merge_margin <= cheek_1 + (rows - 1) * pitch,
    str("the rebate's start (", rebate_bottom,
        ") must sit below the top slit's cheek (",
        cheek_1 + (rows - 1) * pitch, ") minus ", merge_margin,
        " so the top slit merges into the rebate — use a shorter",
        " plate"));
assert(pane_top > pane_step && pane_step > pane_bottom,
    str("pane heights out of order: bottom ", pane_bottom, ", step ",
        pane_step, ", top ", pane_top));
assert(part == "all" || part == "side" || part == "bottom" || part == "top"
    || part == "pane" || part == "assembly" || part == "side-drawing"
    || part == "side-rear-drawing" || part == "deck-drawing"
    || part == "pane-drawing",
    str("unknown part '", part,
        "' (use 'all', 'side', 'bottom', 'top', 'pane', 'assembly',",
        " 'side-drawing', 'side-rear-drawing', 'deck-drawing' or",
        " 'pane-drawing')"));

/* Cut list and wall-mount positions — echoed on every render */
echo(str("carcass: ", inner_w + 2 * wood, " wide x ", depth, " deep x ",
    side_h, " high (", rows, " rows)"));
echo(str("slit: ", slit_h, " tall x ", slit_depth, " deep, ", pitch,
    " mm pitch, first cheek at Z = ", cheek_1, "; lid overlap ", lid_overlap,
    ", bearing strip ", slit_depth - lid_overlap,
    ", groove-bind margin ", slit_depth - lid_overlap - base_side_clear,
    ", lateral play ", min(base_side_clear, slit_depth - lid_overlap),
    " (base ", base_side_clear, ", rims ", slit_depth - lid_overlap, ")"));
echo(str("back notch: ", notch_depth, " deep x ", notch_width,
    " wide; side boards edge to edge, full height (the rebate starts at Z = ",
    rebate_bottom,
    " and swallows the groove's strip above; the land runs continuous)"));
echo(str("side boards: 2 x ", side_h, " x ", depth, " x ", wood));
echo(str("deck boards: 2 x ", inner_w, " x ", depth, " x ", wood));
echo(str("back pane: ", inner_w + 2 * (notch_depth - pane_side_clear),
    " wide below the step, ", inner_w - 2 * pane_side_clear,
    " above, step ", pane_step - pane_bottom, " from the bottom edge, ",
    pane_top - pane_bottom, " tall, ", pane_t,
    " thick, seating flush with the back edge, insertion margin ",
    slit_depth - (notch_depth - pane_side_clear)));
echo(str("routing, side board (x2): back notch — 1 rail-offset pass removing exactly ",
    notch_width, " wide by ", notch_depth,
    " deep, edge to edge (full height); slits — ",
    2 * rows, " passes (2 per row, offset ~", slit_h - bit_d, "), each ",
    slit_depth, " deep, rail-guided, full depth; hanger-plate rebate — 2 rail passes (the bit plus a ",
    wood - bit_d, " shaving) across the full ", wood, " width, ",
    plate_emboss, " plunge, from its stop block at Z = ", rebate_bottom, " to the top edge"));
echo(str("routing, bottom + top boards (identical pieces): back notch — 1 rail-offset pass each, removing exactly ",
    notch_width, " wide by ", notch_depth, ", edge to edge"));
echo("routing, pane: circular saw — rip to the wide lower width, crosscut to overall height (the precision edges); jigsaw — the two step corners, just outside the line (clearance only, no routing)");
echo(str("wall screws: x = +/-", inner_w / 2 + plate_x, " from the carcass centerline (spacing ",
    inner_w + 2 * plate_x, "), keyhole centers z = ", keyhole_z,
    " above the bottom edge; hung, the shelf settles ", keyhole_drop, " lower"));
echo(str("plate install: mark keyhole centers z = ", keyhole_z,
    " on both rear bands, set the plates into the rebate, screw through their holes into the backing"));

/* Keyhole hanger plate (Schrankaufhänger mit Schlüssellochung), picture-
   frame style, drawn in the side board's frame on the rear edge: the
   plate sits recessed in the rebate routed into the band's rear face,
   its crown's back face flush with the wood's back plane — rim, pane
   and plate crowns bear on the wall together — centered on the top
   slit: the fastening screws land in the webs below and above
   (asserted), the plate's body floats over the slit's void, and the
   keyhole rides the slit's band; its position is set at install from
   the echoed keyhole center, centered across the thickness and riding
   the rebate floor's uniform backing, its plane parallel to the wall,
   long axis vertical, wide round keyhole entry at the bottom with the
   narrow slot rising above it. The emboss covers only the keyhole
   region: the two screw holes with their measured ø5 dishes sit in
   the flat base outside the crown. Flushness is the WALL screws'
   constraint: their 4 x 40-50 countersunk heads nest in the emboss
   pockets with about a millimetre spare under the pocket floor, so
   the coplanar back bears on the wall at once, a whisker of
   drive-depth gap adjusting an uneven wall. The mounting screws'
   heads seat at the base's back plane — plate_emboss - plate_t
   behind the crown's wall-bearing plane, fully clear of the wall
   contact inside the drive-depth standoff, so their proudness is
   harmless; the dishes center them on their bores. */
module hanger_plate() {
    color("Silver")
        // Recessed: the base rides on the pocket floor, the crown's
        // back face lands flush on the wood's back plane.
        translate([0, plate_emboss, 0])
        difference() {
            union() {
                // Stamped construction, two layers. Base layer (against
                // the pocket floor): the stadium outline (measured: both
                // ends semicircular, radius plate_w/2, overall plate_len
                // including the caps) MINUS a big channel — the hull of
                // two keyhole_d circles, one at the entry's center, one
                // at the slot-end circle's center — so the channel is
                // open at the full entry diameter all the way up to the
                // slot-end center. The wall screw's head lives inside
                // this pocket as the shank rises into the slot, needing
                // no clearance beyond the wall — so the plate needs no
                // relief groove below it.
                rotate([90, 0, 0])
                    linear_extrude(height = plate_t)
                        difference() {
                            hull() {
                                translate([plate_x,
                                           plate_bottom + plate_w / 2])
                                    circle(d = plate_w);
                                translate([plate_x, plate_bottom + plate_len
                                                          - plate_w / 2])
                                    circle(d = plate_w);
                            }
                            hull() {
                                translate([plate_x, keyhole_z])
                                    circle(d = keyhole_d);
                                translate([plate_x, keyhole_z + keyhole_drop
                                                          - keyhole_slot_w / 2])
                                    circle(d = keyhole_d);
                            }
                        }
                // Crown layer (plate_t to plate_emboss): the embossed pad
                // (measured: 3 mm total at the keyhole region only) — a
                // rounded rectangle covering the keyhole opening and the
                // base's big channel beneath it, full plate width, corner
                // radius 4; the screw holes and their ø5 dishes sit in
                // the flat base outside this footprint (asserted) —
                // MINUS the keyhole opening: the measured entry circle
                // unioned with the narrow slot rising to its rounded end,
                // which cradles the shank.
                translate([0, -plate_t, 0])
                    rotate([90, 0, 0])
                        linear_extrude(height = plate_emboss - plate_t)
                            difference() {
                                translate([plate_x, pad_mid])
                                    offset(4)
                                        square([plate_w - 8,
                                                keyhole_total - 2],
                                               center = true);
                                union() {
                                    translate([plate_x, keyhole_z])
                                        circle(d = keyhole_d);
                                    hull() {
                                        translate([plate_x, keyhole_z])
                                            circle(d = keyhole_slot_w);
                                        translate([plate_x,
                                                   keyhole_z + keyhole_drop
                                                   - keyhole_slot_w / 2])
                                            circle(d = keyhole_slot_w);
                                    }
                                }
                            }
            }
            // plate fastening screws, symmetric about the plate's
            // midpoint: the ø3.8 bores through the flat base, the
            // measured ø5 countersink dishes stamped into the base's
            // back face (the wall side; cone angle assumed 90°). The
            // heads seat at the base's back plane — plate_emboss -
            // plate_t behind the crown's wall-bearing plane, fully
            // clear of the wall contact inside the drive-depth
            // standoff; the dishes center them on their bores.
            for (dz = [plate_screw_spacing / 2, -plate_screw_spacing / 2]) {
                translate([plate_x, -plate_t - 1,
                           plate_bottom + plate_len / 2 + dz])
                    rotate([-90, 0, 0])
                        cylinder(d = plate_screw_d, h = plate_t + 2);
                translate([plate_x, -plate_t,
                           plate_bottom + plate_len / 2 + dz])
                    rotate([-90, 0, 0])
                        cylinder(d1 = csk_d, d2 = plate_screw_d,
                                 h = (csk_d - plate_screw_d) / 2);
            }
        }
}

/* Side board: one drawing serves both sides — the second board is flipped
   in use, so no mirrored geometry is needed. */
module side_board() {
    color("Peru")
    difference() {
        cube([wood, depth, side_h]);

        // Back notch: notch_depth deep, notch_width wide, cut into the
        // inner face at the back edge (open at the back), running edge
        // to edge the full board height — one rail-offset pass with no
        // stop block. The rebate, routed from its stop line at the same
        // depth setting and at least the groove's width (asserted),
        // already removes the groove's strip above that line, so the
        // full-height cut changes nothing: identical final solid. The
        // pane's wide section rides the land through the junction
        // without a step.
        translate([-1, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = notch_depth + 1)
                    translate([-1, -1])
                        square([notch_width + 1, side_h + 2]);

        // Slits: one per row, slit_h tall and slit_depth deep, running the
        // full depth from the front edge into the back notch. Row k's
        // bottom cheek sits at cheek_1 + (k - 1) * pitch — the first cheek
        // clears the bottom board by the hanging base.
        for (k = [1:rows])
            translate([-1, -1, cheek_1 + (k - 1) * pitch])
                cube([slit_depth + 1, depth + 2, slit_h]);

        // Joinery documentation, once per corner zone (bottom and top
        // board bands): two dowel holes and two screw through-holes.
        if (show_dowels)
            for (zy = [wood / 2, side_h - wood / 2])
                for (yy = dowel_yf * depth)
                    translate([-1, yy, zy])
                        rotate([0, 90, 0])
                            cylinder(d = dowel_d,
                                     h = dowel_depth_side + 1);
        if (show_screws)
            for (zy = [wood / 2, side_h - wood / 2])
                for (yy = screw_yf * depth)
                    translate([-1, yy, zy])
                        rotate([0, 90, 0])
                            cylinder(d = screw_d, h = wood + 2);

        // Wall-mount documentation: the hanger-plate pocket and the
        // fastening-screw pilots, into the full-thickness rear band.
        if (wall_mount) {
            // The rebate: the band's rear face routed plate_emboss deep
            // across the full stock width, from its stop block (the
            // design's only one) to the top edge — open there. The
            // plate sits recessed with its crown's back face flush with
            // the wood's back plane, so rim, pane and plate crowns bear
            // on the wall together; its position is set at install (mark
            // the echoed keyhole center) and screwed into the floor's
            // backing. Two foolproof rail passes: the bit plus a
            // wood - bit_d shaving for the full width, the plunge depth
            // one router setting with the pane groove's width
            // (plate_emboss == notch_width here), and the floor keeps
            // wood - plate_emboss of stock under the plate.
            translate([-1, -1, rebate_bottom])
                cube([wood + 2, plate_emboss + 1,
                      side_h - rebate_bottom + 1]);
            // Pilot holes for the plate's fastening screws, drilled
            // through the rebate floor into the band.
            for (dz = [plate_screw_spacing / 2, -plate_screw_spacing / 2])
                translate([plate_x, -1,
                           plate_bottom + plate_len / 2 + dz])
                    rotate([-90, 0, 0])
                        cylinder(d = plate_screw_pilot_d,
                                 h = plate_emboss + plate_pilot_depth + 1);
        }
    }

    // The keyhole plate itself, drawn in its installed position: recessed
    // in the rebate, crown flush with the back plane.
    if (wall_mount)
        hanger_plate();
}

/* Deck board (bottom or top): spans between the side boards, purely
   structural — no box touches it. The back notch is cut into the inner
   face: the bottom board's top face, the top board's bottom face. */
module deck_board(is_top) {
    color("Peru")
    difference() {
        cube([inner_w, depth, wood]);

        // Back notch, full width, on the inner face: one rail-offset pass
        // removing exactly notch_width.
        if (is_top)
            translate([-1, -1, -1])
                cube([inner_w + 2, notch_width + 1, notch_depth + 1]);
        else
            translate([-1, -1, wood - notch_depth])
                cube([inner_w + 2, notch_width + 1, notch_depth + 1]);

        // Dowel holes in each end face, matching the side-board corner
        // zones (same depth positions; the thickness centers line up with
        // the side boards' band centers in the assembled carcass).
        if (show_dowels)
            for (yy = dowel_yf * depth) {
                translate([-1, yy, wood / 2])
                    rotate([0, 90, 0])
                        cylinder(d = dowel_d,
                                 h = dowel_depth_deck + 1);
                translate([inner_w + 1, yy, wood / 2])
                    rotate([0, -90, 0])
                        cylinder(d = dowel_d,
                                 h = dowel_depth_deck + 1);
            }
        // Screw pilots in each end face, matching the side boards'
        // through-holes: clearance holes in the through-board, pilots
        // in the receiving board.
        if (show_screws)
            for (yy = screw_yf * depth) {
                translate([-1, yy, wood / 2])
                    rotate([0, 90, 0])
                        cylinder(d = screw_pilot_d,
                                 h = screw_pilot_depth + 1);
                translate([inner_w + 1, yy, wood / 2])
                    rotate([0, -90, 0])
                        cylinder(d = screw_pilot_d,
                                 h = screw_pilot_depth + 1);
            }
    }
}

/* Back pane: a rect pane_t slab with the two upper step corners cut
   off. The rear void runs continuous — the groove runs edge to edge,
   the rebate deepening it to the full stock width above its start
   line — so the wide lower section rides one
   land from the bottom edge right up to the step (its edges reaching
   the groove floors minus pane_side_clear), stepping narrow just below
   the hanger plates: the step clears the plate's bottom edge by
   pane_plate_clear, and the narrow upper section passes between the
   side boards' inner faces, clearing them and the plates' inner edges
   laterally. Modeled flat in its own frame: X = width, Y = height
   from the bottom edge, Z = thickness (the Z = pane_t face is the
   front, toward the boxes). */
module back_pane() {
    lower_w = inner_w + 2 * (notch_depth - pane_side_clear);
    color("BurlyWood")
        difference() {
            cube([lower_w, pane_top - pane_bottom, pane_t]);
            translate([-1, pane_step - pane_bottom, -1])
                cube([notch_depth + 1, pane_top - pane_step + 1, pane_t + 2]);
            translate([lower_w - notch_depth, pane_step - pane_bottom, -1])
                cube([notch_depth + 1, pane_top - pane_step + 1, pane_t + 2]);
        }
}

/* Flat label for the "all" net view: thin extruded text lying in the net
   plane, in the empty space just beyond a panel's front edge, in a
   contrasting color so it pops against the wood-toned geometry in preview
   and rendered PNGs. Headless text rendering needs a system font; when
   none is available openscad warns and draws nothing — disable with
   show_labels. */
module panel_label(txt) {
    color("DimGray")
        linear_extrude(height = 2)
            text(txt, size = 48, halign = "center", valign = "baseline");
}

/* ---- Shop-drawing primitives (2D) ---- */

/* Straight line segment: a bar of width w from p1 to p2. */
module seg(p1, p2, w = draw_w_feature) {
    d = p2 - p1;
    translate(p1) rotate([0, 0, atan2(d[1], d[0])])
        translate([0, -w / 2]) square([norm(d), w]);
}

/* Dashed line (centerlines): alternating dashes and gaps. */
module dashed(p1, p2, dash = 14, gap = 4, w = dim_line_w) {
    d = p2 - p1;
    ln = norm(d);
    n = floor(ln / (dash + gap));
    for (i = [0:n])
        seg(p1 + d * ((i * (dash + gap)) / ln),
            p1 + d * (min(i * (dash + gap) + dash, ln) / ln), w);
}

/* Circle outline: a ring of line weight w. */
module ring(c, dia, w = draw_w_feature) {
    translate(c) difference() { circle(d = dia); circle(d = dia - 2 * w); }
}

/* Center-mark cross. */
module xmark(c, l = 4) {
    seg([c[0] - l, c[1]], [c[0] + l, c[1]], dim_line_w);
    seg([c[0], c[1] - l], [c[0], c[1] + l], dim_line_w);
}

/* Circular-arc line of weight w: an annular segment. */
module aline(c, r, a0, a1, w = draw_w_feature) {
    steps = max(2, ceil(abs(a1 - a0) / 6));
    polygon(concat(
        [for (i = [0:steps])
            [c[0] + r * cos(a0 + (a1 - a0) * i / steps),
             c[1] + r * sin(a0 + (a1 - a0) * i / steps)]],
        [for (i = [steps:-1:0])
            [c[0] + (r - w) * cos(a0 + (a1 - a0) * i / steps),
             c[1] + (r - w) * sin(a0 + (a1 - a0) * i / steps)]]));
}

/* Board outline: the closed polygon drawn as a frame of weight w. */
module frame(pts, w = draw_w_outline) {
    difference() { polygon(pts); offset(delta = -w) polygon(pts); }
}

/* Dimension annotation: extension lines from the measured points, a
   dimension line with solid arrowheads, and the value's label. The
   label string is derived by the caller from the model's parameters —
   a dimension that recomputes cannot lie. Labels are placed by the
   measured ink offsets (dim_ink_top/bottom): valign claims are
   unreliable in 2021.01, so the anchor is computed to keep the ink
   dim_text_gap clear of the line on the label's side — the SVG
   checker asserts that gap in the export. Vertical dims read
   bottom-up: pass p1 below p2. lshift slides the label along the
   line. Every piece keeps a junction gap so it stays its own contour
   in the SVG export. */
module dim(p1, p2, off, label, lshift = 0) {
    d = p2 - p1;
    ln = norm(d);
    ang = atan2(d[1], d[0]);
    nrm = [-sin(ang), cos(ang)];
    sgn = off >= 0 ? 1 : -1;
    a = p1 + off * nrm;
    b = p2 + off * nrm;
    for (t = [p1, p2])
        seg(t + sgn * 1 * nrm, t + sgn * (abs(off) - draw_gap) * nrm,
            dim_line_w);
    arrow_i = [[0, 0], [dim_arrow_l, dim_arrow_w / 2],
               [dim_arrow_l, -dim_arrow_w / 2]];
    arrow_o = [[0, 0], [-dim_arrow_l, dim_arrow_w / 2],
               [-dim_arrow_l, -dim_arrow_w / 2]];
    if (ln >= 2 * dim_arrow_l + 6) {
        translate(a) rotate(ang) polygon(arrow_i);
        translate(b) rotate(ang + 180) polygon(arrow_i);
        seg(a + d * ((dim_arrow_l + draw_gap) / ln),
            b - d * ((dim_arrow_l + draw_gap) / ln), dim_line_w);
    } else {
        translate(a) rotate(ang) polygon(arrow_o);
        translate(b) rotate(ang + 180) polygon(arrow_o);
        seg(a + d * (draw_gap / ln), b - d * (draw_gap / ln), dim_line_w);
    }
    txt = sgn * (dim_line_w / 2 + dim_text_gap
                 + (sgn > 0 ? dim_ink_bottom : dim_ink_top)
                   * dim_text_size);
    translate((a + b) / 2 + lshift * (d / ln) + txt * nrm)
        rotate(ang)
            text(label, size = dim_text_size, halign = "center",
                 valign = "baseline");
    echo(str("dim: ", label));
}

/* Leader callout: a line from a feature point angled out to a short
   horizontal shoulder, the label riding the shoulder past its tip.
   Drilled features take leader callouts, not dimension lines; the
   label string derives from the parameters as always. */
module leader(start, label, ang, len = 14, shoulder = 6) {
    elbow = start + len * [cos(ang), sin(ang)];
    sdir = cos(ang) >= 0 ? 1 : -1;
    tip = [elbow[0] + sdir * shoulder, elbow[1]];
    seg(start, elbow, dim_line_w);
    seg(elbow, tip, dim_line_w);
    translate([tip[0] + sdir * draw_gap, elbow[1] + leader_ink_gap])
        text(label, size = dim_text_size,
             halign = sdir > 0 ? "left" : "right", valign = "baseline");
    echo(str("dim: ", label));
}

/* Diameter callout: a leader leaving the feature's rim. */
module dim_dia(c, d, label, ang, len = 14) {
    leader([c[0] + d / 2 * cos(ang), c[1] + d / 2 * sin(ang)], label,
           ang, len);
}

/* Drawing title, baseline-anchored. */
module dtitle(txt, at) {
    translate(at)
        text(txt, size = dim_text_size, halign = "left",
             valign = "baseline");
}

/* Side board, inner face — the routed face, true to scale in the face
   frame: X across the board depth (back edge at 0), Z up. The rebate
   sits on the rear face and appears edge-on as its dashed extent; the
   rear drawing details it. The xmark on that extent is the keyhole
   center's install mark — the plate's position is set from it at
   install (BUILD.md, the echoed keyhole height); the keyhole itself is
   the plate's opening and no wood cut. */
module side_drawing() {
    og = draw_w_outline + draw_gap;   // clear the frame band's inner edge
    fg = draw_w_feature / 2 + draw_gap;
    frame([[0, 0], [depth, 0], [depth, side_h], [0, side_h]]);
    seg([notch_width, og], [notch_width, side_h - og]);
    seg([og, rebate_bottom], [notch_width - fg, rebate_bottom]);
    for (k = [1:rows]) {
        zc = cheek_1 + (k - 1) * pitch;
        seg([notch_width + fg, zc], [depth - og, zc]);
        seg([notch_width + fg, zc + slit_h], [depth - og, zc + slit_h]);
        dashed([og, zc + slit_h / 2], [depth + 8, zc + slit_h / 2]);
    }
    for (zy = [wood / 2, side_h - wood / 2]) {
        for (yy = dowel_yf * depth) {
            ring([yy, zy], dowel_d);
            xmark([yy, zy]);
        }
        for (yy = screw_yf * depth) {
            ring([yy, zy], screw_d);
            xmark([yy, zy]);
        }
    }
    dashed([notch_width / 2, rebate_bottom], [notch_width / 2, side_h - 6]);
    xmark([notch_width / 2, keyhole_z]);
    if (show_dims) {
        dim([0, 0], [depth, 0], -30, str(depth));
        dim([0, 0], [0, side_h], 28, str(side_h));
        dim([0, 0], [0, cheek_1], 52, str(cheek_1));
        dim([0, 0], [0, rebate_bottom], 76, str(rebate_bottom));
        dim([depth, cheek_1 + slit_h / 2],
            [depth, cheek_1 + slit_h / 2 + pitch], -30, str(pitch));
        dim([depth, cheek_1], [depth, cheek_1 + slit_h], -54, str(slit_h));
        dim([depth, keyhole_z], [depth, side_h], -30,
            str(side_h - keyhole_z));
        dim([depth, side_h - wood / 2], [depth, side_h], -54,
            str(wood / 2));
        dim([0, 0], [notch_width, 0], -12, str(notch_width));
        dim([0, 0], [(screw_yf * depth)[0], 0], -54,
            str((screw_yf * depth)[0]));
        dim([0, 0], [(dowel_yf * depth)[0], 0], -78,
            str((dowel_yf * depth)[0]));
        dim([0, 0], [(dowel_yf * depth)[1], 0], -102,
            str((dowel_yf * depth)[1]));
        dim([0, 0], [(screw_yf * depth)[1], 0], -126,
            str((screw_yf * depth)[1]));
        dim_dia([(dowel_yf * depth)[1], side_h - wood / 2], dowel_d,
                str("ø", dowel_d, " × ", dowel_depth_side), 135);
        dim_dia([(screw_yf * depth)[0], side_h - wood / 2], screw_d,
                str("ø", screw_d, " csk"), 45);
    }
    dtitle("side board - inner face (1:1)", [0, -160]);
    dtitle("Z from the bottom edge · Y from the back edge · rows pitched from the first cheek",
           [0, -175]);
}

/* Side board, rear face — the band carrying the rebate and the plate
   pilots, true to scale: X across the stock thickness (inner face at
   0), Z up. Wood operations only: the shop drawings tell the bench
   what to do to the slab, and the plate is purchased hardware — its
   outline, keyhole and bores carry no wood cut, so they live in the
   install story (BUILD.md, the echoed keyhole height) instead. The
   pilots dimension from the wood's own datums: heights from the
   board's edges, the pair straddling the top slit's opening on the
   stock's thickness centerline. */
module side_rear_drawing() {
    og = draw_w_outline + draw_gap;   // clear the frame band's inner edge
    fg = draw_w_feature / 2 + draw_gap;
    psmid = plate_bottom + plate_len / 2;
    ztop = cheek_1 + (rows - 1) * pitch;   // the top slit's cheek
    frame([[0, 0], [wood, 0], [wood, side_h], [0, side_h]]);
    seg([notch_depth, og], [notch_depth, rebate_bottom]);
    seg([notch_depth + fg, rebate_bottom], [wood - og, rebate_bottom]);
    dashed([og, rebate_bottom], [notch_depth - fg, rebate_bottom]);
    // The top slit opens through the rebate floor between the pilots.
    seg([og, ztop], [slit_depth - fg, ztop]);
    seg([og, ztop + slit_h], [slit_depth - fg, ztop + slit_h]);
    seg([slit_depth, ztop + fg], [slit_depth, ztop + slit_h - fg]);
    for (dz = [plate_screw_spacing / 2, -plate_screw_spacing / 2]) {
        ring([plate_x, psmid + dz], plate_screw_pilot_d);
        xmark([plate_x, psmid + dz]);
    }
    if (show_dims) {
        dim([0, 0], [wood, 0], -30, str(wood));
        dim([0, 0], [notch_depth, 0], -54, str(notch_depth));
        dim([0, 0], [wood / 2, 0], -78, str(wood / 2));
        dim([0, 0], [0, side_h], 28, str(side_h));
        dim([0, 0], [0, psmid - plate_screw_spacing / 2], 52,
            str(psmid - plate_screw_spacing / 2));
        dim([0, 0], [0, rebate_bottom], 76, str(rebate_bottom));
        dim([wood, psmid - plate_screw_spacing / 2],
            [wood, psmid + plate_screw_spacing / 2], -30,
            str(plate_screw_spacing));
        dim([wood, psmid + plate_screw_spacing / 2],
            [wood, side_h], -54,
            str(side_h - psmid - plate_screw_spacing / 2));
        dim_dia([plate_x, psmid - plate_screw_spacing / 2],
                plate_screw_pilot_d,
                str("ø", plate_screw_pilot_d, " × ", plate_pilot_depth),
                -60, 20);
    }
    dtitle("side board - rear face (1:1)", [0, -110]);
    dtitle("Z from the bottom edge · X from the inner face", [0, -125]);
}

/* Deck board (bottom = top), inner face — true to scale: X across the
   width, Y the depth (back edge at 0). The back notch reads as the
   full-width band; the end-face dowel axes poke in as centerlines. */
module deck_drawing() {
    og = draw_w_outline + draw_gap;   // clear the frame band's inner edge
    frame([[0, 0], [inner_w, 0], [inner_w, depth], [0, depth]]);
    seg([og, notch_width], [inner_w - og, notch_width]);
    for (yy = concat(dowel_yf, screw_yf) * depth) {
        dashed([og, yy], [40, yy]);
        dashed([inner_w - 40, yy], [inner_w - og, yy]);
        xmark([0, yy]);
        xmark([inner_w, yy]);
    }
    if (show_dims) {
        dim([0, 0], [inner_w, 0], -30, str(inner_w));
        dim([inner_w, 0], [inner_w, depth], -30, str(depth));
        dim([0, 0], [0, notch_width], 30, str(notch_width));
        dim([0, 0], [0, (dowel_yf * depth)[0]], 54,
            str((dowel_yf * depth)[0]));
        dim([0, 0], [0, (dowel_yf * depth)[1]], 78,
            str((dowel_yf * depth)[1]));
        leader([0, (dowel_yf * depth)[0]],
               str("ø", dowel_d, " × ", dowel_depth_deck), 135);
        leader([0, (screw_yf * depth)[0]],
               str("ø", screw_pilot_d, " × ", screw_pilot_depth), 70);
    }
    dtitle("deck board - inner face (bottom = top, 1:1)", [0, -110]);
    dtitle("Y from the back edge · both ends identical", [0, -125]);
}

/* Back pane, front face — true to scale: X the width, Y up from the
   bottom edge; the stepped outline carries the step cut at each upper
   corner. */
module pane_drawing() {
    lower_w = inner_w + 2 * (notch_depth - pane_side_clear);
    upper_w = inner_w - 2 * pane_side_clear;
    total_h = pane_top - pane_bottom;
    step_y = pane_step - pane_bottom;
    frame([[0, 0], [lower_w, 0], [lower_w, step_y],
           [lower_w - notch_depth, step_y], [lower_w - notch_depth, total_h],
           [notch_depth, total_h], [notch_depth, step_y], [0, step_y]]);
    if (show_dims) {
        dim([0, 0], [lower_w, 0], -30, str(lower_w));
        dim([lower_w, 0], [lower_w, total_h], -30, str(total_h));
        dim([lower_w, 0], [lower_w, step_y], -54, str(step_y));
        dim([notch_depth, total_h], [lower_w - notch_depth, total_h], 30,
            str(upper_w));
        dim([lower_w - notch_depth, step_y], [lower_w, step_y], 12,
            str(notch_depth));
    }
    dtitle(str(pane_t, " mm HDF - front face (1:1)"), [0, -110]);
    dtitle("heights from the bottom edge · widths overall", [0, -125]);
}

/* Presentation layout ("all"): the carcass unfolded paper-box-style into
   one flat strip — side, bottom, side, top — in ring order, with a small
   presentation gap (net_gap) between adjacent boards. Every panel lies one
   stock thickness deep in Z with its routed face up and its back edge on
   the common y = 0 line, so a single view shows the full cut set. The
   left side panel hinges at the bottom board's left end, the right side
   panel at its right end, and the top board unfolds from the right side
   board's far (top) edge, flipped inner-face-up because the two deck
   pieces are identical. The back pane unfolds behind the bottom board:
   hinged at its back edge across the gap, front face up, lifted 1 mm off
   the plane so its thin stock never coincides with the boards. */
module all_boards() {
    pane_h = pane_top - pane_bottom;
    right_x = inner_w + net_gap;            // right side panel, near edge
    top_x = inner_w + side_h + 2 * net_gap; // top panel, near edge
    translate([-net_gap, 0, wood])
        mirror([1, 0, 0])
            rotate([0, 90, 0])
                side_board();
    deck_board(false);
    translate([right_x, 0, wood])
        rotate([0, 90, 0])
            side_board();
    translate([top_x + inner_w, 0, wood])
        rotate([0, 180, 0])
            deck_board(true);
    translate([pane_side_clear - notch_depth, -net_gap, 1])
        mirror([0, 1, 0])
            back_pane();
    if (show_labels) {
        translate([-net_gap - side_h / 2, depth + 15, 0]) panel_label("side");
        translate([inner_w / 2, depth + 15, 0]) panel_label("bottom");
        translate([right_x + side_h / 2, depth + 15, 0]) panel_label("side");
        translate([top_x + inner_w / 2, depth + 15, 0]) panel_label("top");
        // The pane label sits south of the far edge: the baseline anchors
        // a full text height (ascenders included, ~size) plus 10 mm clear
        // of the pane, so the whole text box stays off it.
        translate([inner_w / 2, -(net_gap + pane_h) - 10 - 48, 0])
            panel_label("pane");
    }
}

/* Box placeholder: the organizer box's stepped cross-section — the lower
   section (height lower_h) is narrower than the lid section by step per
   side; lid up. Placeholder geometry standing in for the real boxes. */
module box_placeholder() {
    color("SteelBlue")
        union() {
            translate([step, 0, 0])
                cube([box.x - 2 * step, box.y, lower_h]);
            translate([0, 0, lower_h])
                cube([box.x, box.y, box.z - lower_h]);
        }
}

/* Assembly view: the carcass assembled in its own frame — X across the
   width (the sides' inner faces at 0 and inner_w), Y depth with the back
   at 0, Z height — with the boxes, pane and hanger plates in position.
   The exploded toggle spreads the parts along their assembly paths:
   side boards outward, top board up, bottom board down, boxes forward;
   the pane drops back along its entry axis — it slides in from behind,
   so the explosion retracts it exactly the way it came in. The show_pane
   toggle hides the pane here for seeing the boxes through the carcass;
   the net and pane views always show it. */
module assembly_view() {
    d = exploded ? 150 : 0;
    translate([-d, 0, 0])
        mirror([1, 0, 0])
            side_board();
    translate([inner_w + d, 0, 0])
        side_board();
    translate([0, 0, -d])
        deck_board(false);
    translate([0, 0, side_h - wood + d])
        deck_board(true);
    if (show_pane)
        translate([pane_side_clear - notch_depth, notch_width - d, pane_bottom])
            rotate([90, 0, 0])
                back_pane();
    for (k = [1:rows])
        translate([(inner_w - box.x) / 2,
                   notch_width + d, cheek_1 + (k - 1) * pitch - lower_h])
            box_placeholder();
}

if (part == "all")
    all_boards();
else if (part == "side")
    side_board();
else if (part == "bottom")
    deck_board(false);
else if (part == "top")
    deck_board(true);
else if (part == "pane")
    back_pane();
else if (part == "side-drawing")
    side_drawing();
else if (part == "side-rear-drawing")
    side_rear_drawing();
else if (part == "deck-drawing")
    deck_drawing();
else if (part == "pane-drawing")
    pane_drawing();
else
    assembly_view();
