// small-parts-shelf — a parametric rack for small-parts organizer boxes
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
// stiffens the carcass: seated in back notches up to
// notch_stop, riding between the side boards' inner faces above (stepped
// in width there), and slid in from behind — through the groove mouths
// at the rear edge — once the top board is on.
//
// One straight router bit cuts all the routing: the back notches are
// single rail-offset passes removing exactly notch_width (the side
// boards' pass stops at notch_stop, every other pass runs edge to edge);
// each slit is two stacked passes against a guide rail (the bit diameter
// is smaller than the slit height); the hanger-plate rebate is two rail
// passes across the full stock width — the bit plus a shaving pass —
// plunged to one depth with the pane groove, stopped just above the
// notch's rounded runout and running open off the top edge. The pane
// is sawn, not routed — its cutting sequence is in the echoed routing
// table.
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
notch_depth = 10;             // back-notch depth into the board thickness; the pane's nailing land is this wide
slit_depth  = 10;             // groove depth into the board thickness; equals notch_depth by default — one plunge setting for every groove
top_gap    = 50;              // clearance band between the topmost slit and the top board; sized so the hanger plate clears the scallop above the stopped notch

/* Material and tooling */
wood       = 18;              // caliper: side/bottom/top stock thickness — measured
pane_t     = 3;               // caliper: HDF pane thickness — measured
bit_d      = 16;              // caliper: straight router bit diameter — measured; sets the slit two-pass offset

/* Clearances */
vert_clear = 7;               // vertical gap above each box's lid, under the next box's hanging base
front_recess = 4;             // box front sits this far behind the carcass front
base_side_clear = 1;          // play between each box's hanging base and the side boards' inner faces, per side
slit_top_clear = 1.5;         // play above the lid section inside its slit
base_hang_clear = 2;          // the first slit's cheek clears the bottom board by the hanging base plus this
pane_side_clear = 0.5;        // pane side play, per side: lower edges stop short of the groove floors, upper section clears the sides
pane_step_clear = 2;          // pane step sits this far below the groove stop line, measured at the pane's front-face plane
notch_width_clear = 0;        // zero clearance by the user's call: the pane fills its groove exactly, back face flush with the wood's back plane — bump if the HDF binds on entry

/* Toggles */
wall_mount = true;            // keyhole-plate wall-mount documentation
show_dowels = true;           // dowel-hole documentation
show_screws = true;           // screw through-hole documentation
show_labels = true;           // panel labels in the "all" net view
exploded  = false;            // "assembly" view: spread the parts along their assembly paths
show_pane = true;             // "assembly" view: hide the pane to see the boxes through the carcass

/* Keyhole hanger plate — measured values */
plate_len  = 45;   // caliper: overall plate length as mounted (vertical) — measured
plate_w    = 16;   // caliper: overall plate width — measured
plate_t    = 1;   // caliper: the plate's base thickness — measured
plate_emboss = 3; // caliper: total thickness at the embossed keyhole region — measured (a 2 mm raised pocket)
keyhole_d  = 9.5;  // caliper: the round entry's widest diameter — measured
keyhole_off = 19;  // caliper: the round entry's center from the plate's lower end — measured (the keyhole sits off-center)
keyhole_slot_w = 4.5; // caliper: the narrow slot's width — measured
keyhole_total = 18; // caliper: the keyhole opening's full height, entry bottom to slot apex — measured
plate_z    = 32;      // keyhole center this far below the top edge; at least plate_len - keyhole_off + 5 so the plate fits under the edge
plate_screw_d  = 3.8; // caliper: fastening-screw hole diameter — measured
plate_screw_spacing = 34;  // caliper: the screw pair's spacing — ø3.8 holes symmetric about the plate's midpoint (confirmed), at 5.5 and 39.5 mm from the lower end; the keyhole center sits 3.5 mm below the pair's midpoint
plate_bottom_margin = 2;  // the plate's bottom edge clears the scallop's apex by this: the plate rides the rebate floor's uniform backing
rebate_clear  = 2;        // the rebate's bottom clears the scallop's apex by this margin

/* Part selector: "all", "side", "bottom", "top", "pane" or "assembly" */
part = "all";
net_gap = 25;                // "all" net view: presentation gap between adjacent boards

$fn = 32;

/* Joinery hardware (documented hole sizes) */
dowel_d     = 8;    // fluted beech dowels 8 x 40: 20 mm into each board
dowel_depth = 20;   // dowel hole depth per joint
screw_d     = 4.5;  // screws 4.5 x 60-70, driven through the sides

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
cheek_1     = wood + lower_h + base_hang_clear;  // first slit's cheek: clears the bottom board by the hanging base
side_h      = wood + (cheek_1 - wood) + (rows - 1) * pitch
              + (box.z - lower_h) + top_gap + wood;
depth       = notch_width + box.y + front_recess;
plate_x     = wood / 2;                  // plate center: centered across the rear edge thickness
keyhole_z   = side_h - plate_z;          // keyhole center height on the side board
plate_bottom = keyhole_z - keyhole_off;  // the plate's lower edge (the keyhole sits off-center)
scallop_apex = sqrt(pow(bit_d / 2, 2) - pow(bit_d / 2 - notch_width, 2));  // the rounded end's rise above the stop line at the back edge
band_clear  = scallop_apex + plate_bottom_margin;  // plate band: from the stop line past the scallop's apex
notch_stop  = plate_bottom - band_clear;  // notch stops just below the plate; the band above carries it
rebate_bottom = notch_stop + scallop_apex + rebate_clear;  // the rebate: full width, from above the scallop to the top edge
pane_bottom = wood - notch_depth + 1;    // pane bottom edge: 1 mm above the bottom board's land
pane_top    = side_h - wood + notch_depth - 1.5;  // pane top edge: 1.5 mm below the top board's land
pane_step   = notch_stop - pane_step_clear;  // pane step: clears the groove stop line at the pane's front-face plane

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
assert(notch_stop >= cheek_1 + (rows - 1) * pitch + slit_h + 2,
    str("notch_stop (", notch_stop, ") must clear the top slit's ceiling (",
        cheek_1 + (rows - 1) * pitch + slit_h,
        ") so every slit merges into the notch — grow top_gap, raise the plate (smaller plate_z), or use a shorter plate"));
assert(plate_bottom >= notch_stop,
    str("plate bottom (", plate_bottom,
        ") must sit on the full-thickness band above notch_stop (", notch_stop, ")"));
assert(plate_bottom + plate_len <= side_h - 5,
    str("plate top (", plate_bottom + plate_len,
        ") must stay 5 mm below the board top (", side_h,
        ") — grow top_gap, raise the plate (larger plate_z), or use a",
        " plate whose keyhole sits lower (smaller keyhole_off)"));
assert(plate_w <= wood,
    str("plate_w (", plate_w, ") must fit the full stock thickness (", wood, ")"));
assert(plate_w / 2 - (plate_screw_spacing / 2 - (plate_len - plate_w) / 2)
        >= plate_screw_d / 2 + 1,
    str("the screw rims must stay inside the stadium outline with margin",
        " — the screws sit ", plate_screw_spacing / 2 - (plate_len - plate_w) / 2,
        " mm into the end caps; narrow the spacing, widen the plate, or",
        " use a shorter plate"));
assert(plate_bottom >= notch_stop + scallop_apex + plate_bottom_margin,
    str("the plate's bottom edge (", plate_bottom,
        ") must clear the scallop's apex (", notch_stop + scallop_apex,
        ") plus ", plate_bottom_margin,
        " of margin — uniform backing under the whole plate; restore",
        " the band_clear derivation or grow top_gap"));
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
assert(rebate_bottom <= plate_bottom,
    str("the rebate's floor (", rebate_bottom,
        ") must start at or below the plate's bottom edge (",
        plate_bottom, ") so the whole plate rides the rebate — shrink",
        " rebate_clear or lower the plate (larger plate_z)"));
assert(pane_top > pane_step && pane_step > pane_bottom,
    str("pane heights out of order: bottom ", pane_bottom, ", step ",
        pane_step, ", top ", pane_top));
assert(part == "all" || part == "side" || part == "bottom" || part == "top"
    || part == "pane" || part == "assembly",
    str("unknown part '", part,
        "' (use 'all', 'side', 'bottom', 'top', 'pane' or 'assembly')"));

/* Cut list and wall-mount positions — echoed on every render */
echo(str("carcass: ", inner_w + 2 * wood, " wide x ", depth, " deep x ",
    side_h, " high (", rows, " rows)"));
echo(str("slit: ", slit_h, " tall x ", slit_depth, " deep, ", pitch,
    " mm pitch, first cheek at Z = ", cheek_1, "; lid overlap ", lid_overlap,
    ", bearing strip ", slit_depth - lid_overlap,
    ", groove-bind margin ", slit_depth - lid_overlap - base_side_clear,
    ", lateral play ", min(base_side_clear, slit_depth - lid_overlap)));
echo(str("back notch: ", notch_depth, " deep x ", notch_width,
    " wide; side boards stopped at Z = ", notch_stop,
    " (the rear band above carries the hanger plate in a flush rebate)"));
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
    " deep, against a stop block at notch_stop; slits — ",
    2 * rows, " passes (2 per row, offset ~", slit_h - bit_d, "), each ",
    slit_depth, " deep, rail-guided, full depth; hanger-plate rebate — 2 rail passes (the bit plus a ",
    wood - bit_d, " shaving) across the full ", wood, " width, ",
    plate_emboss, " plunge, from a stop block at ", rebate_bottom,
    " to the top edge"));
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
   and plate crowns bear on the wall together — its position set at
   install from the echoed keyhole center, centered across the thickness
   and riding the rebate floor's uniform backing above the scallop, its
   plane parallel to the wall, long axis vertical, wide round keyhole
   entry at the bottom with the narrow slot rising above it. The wall
   screw's head lives inside the emboss pocket, needing no clearance
   beyond the wall: a head that fits within the emboss pocket's depth
   lets the screws sit flush with the wall and the whole back bear on
   the wall at once — a wall that is not locally flat there takes a
   whisker of drive-depth gap as the adjustment. */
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
                // (measured: 3 mm total at the keyhole region) — a rounded
                // rectangle covering the keyhole region plus 3 mm margin
                // so its footprint spans the base's channel, full plate
                // width, corner radius 4 (the unstated pad footprint is
                // the modeling choice) — MINUS the keyhole opening: the
                // measured entry circle unioned with the narrow slot
                // rising to its rounded end, which cradles the shank.
                translate([0, -plate_t, 0])
                    rotate([90, 0, 0])
                        linear_extrude(height = plate_emboss - plate_t)
                            difference() {
                                translate([plate_x, keyhole_z
                                           + (keyhole_drop - keyhole_d / 2) / 2])
                                    offset(4)
                                        square([plate_w - 8, keyhole_total - 2],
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
            // plate fastening screws, symmetric about the plate's midpoint,
            // through the base
            for (dz = [plate_screw_spacing / 2, -plate_screw_spacing / 2])
                translate([plate_x, -plate_t - 1,
                           plate_bottom + plate_len / 2 + dz])
                    rotate([-90, 0, 0])
                        cylinder(d = plate_screw_d, h = plate_t + 2);
        }
}

/* Side board: one drawing serves both sides — the second board is flipped
   in use, so no mirrored geometry is needed. */
module side_board() {
    color("Peru")
    difference() {
        cube([wood, depth, side_h]);

        // Back notch: notch_depth deep, notch_width wide, cut into the
        // inner face at the back edge (open at the back), stopped just
        // below the hanger plate — the rear edge above the stop keeps its
        // full thickness and carries the plate in its routed rebate. One
        // rail-offset pass
        // against a stop block: the void is the bit's actual sweep, ending
        // square at notch_stop along the land and rising in the bit's
        // rounded footprint toward the back edge, tangent to the land
        // exactly at notch_stop. The pane's step clears the disc; the
        // plate's screws sit beyond its depth range.
        translate([-1, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = notch_depth + 1)
                    union() {
                        translate([-1, -1])
                            square([notch_width + 1, notch_stop + 1]);
                        translate([notch_width - bit_d / 2, notch_stop])
                            circle(r = bit_d / 2);
                    }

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
                            cylinder(d = dowel_d, h = dowel_depth + 1);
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
            // across the full stock width, from just above the scallop's
            // apex to the top edge — open there, so no stop block. The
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
                        cylinder(d = plate_screw_d, h = 16);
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
                        cylinder(d = dowel_d, h = dowel_depth + 1);
                translate([inner_w + 1, yy, wood / 2])
                    rotate([0, -90, 0])
                        cylinder(d = dowel_d, h = dowel_depth + 1);
            }
    }
}

/* Back pane: a rect pane_t slab with the two upper step corners cut
   off — the step exists because the side boards keep their full
   thickness above the notch stop, so only the wide lower section seats
   in the side-board notch voids (its edges reach the notch floors minus
   pane_side_clear) while the narrow upper section rides between the
   side boards' inner faces (clearing them by pane_side_clear per side).
   The step tops out pane_step_clear below the groove stop line,
   evaluated at the pane's front-face plane — the modeled scallop disc
   is tangent to the land exactly at the stop line, so the step clears
   it; tool-mark clearances belong at the seating plane, not
   the tool's apex. Modeled flat in its own frame: X = width, Y = height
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
   side boards outward, top board up, boxes forward; the pane drops back
   along its entry axis — it slides in from behind, so the explosion
   retracts it exactly the way it came in. The show_pane toggle hides
   the pane here for seeing the boxes through the carcass; the net and
   pane views always show it. */
module assembly_view() {
    d = exploded ? 150 : 0;
    translate([-d, 0, 0])
        mirror([1, 0, 0])
            side_board();
    translate([inner_w + d, 0, 0])
        side_board();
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
else
    assembly_view();
