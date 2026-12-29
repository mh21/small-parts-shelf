OPENSCAD ?= openscad
IMGSIZE = 1200,900

RENDERS = renders/all.png \
          renders/side.png \
          renders/side-inner.png \
          renders/side-back.png \
          renders/side-clean.png \
          renders/bottom.png \
          renders/top.png \
          renders/pane.png \
          renders/assembly.png \
          renders/assembly-exploded.png

SVGS = renders/side-drawing.svg \
       renders/side-rear-drawing.svg \
       renders/deck-drawing.svg \
       renders/pane-drawing.svg

.PHONY: renders svg clean

renders: $(RENDERS)

svg: $(SVGS)

# Shop drawings: pure 2D line-work, so plain SVG export (no --render).
renders/%-drawing.svg: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="$*-drawing"' shelf.scad

# Net and assembly views render in preview mode so the flat material
# colors and labels show; the per-part technical views use CGAL --render.
renders/all.png: shelf.scad
	$(OPENSCAD) -o $@ --imgsize=$(IMGSIZE) --camera=397.5,290,3888,397.5,-117,9 --projection=p shelf.scad

renders/assembly.png: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="assembly"' --imgsize=$(IMGSIZE) --camera=-157.5,1859,1368.5,192.5,159,268.5 --viewall --autocenter --projection=p shelf.scad

renders/assembly-exploded.png: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="assembly"' -D 'exploded=true' --imgsize=$(IMGSIZE) --camera=-207.5,2061.5,1643.5,192.5,161.5,343.5 --viewall --autocenter --projection=p shelf.scad

renders/side.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=-991,-640.5,1168.5,9,158.5,268.5 --projection=p shelf.scad

renders/side-inner.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=-1491,158.5,268.5,9,158.5,268.5 --viewall --autocenter --projection=o shelf.scad

renders/side-back.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=9,-500,508,9,0,508 --projection=p shelf.scad

renders/side-clean.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' -D 'wall_mount=false' -D 'show_dowels=false' -D 'show_screws=false' --imgsize=$(IMGSIZE) --camera=-991,-640.5,1168.5,9,158.5,268.5 --projection=p shelf.scad

renders/bottom.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="bottom"' --imgsize=$(IMGSIZE) --camera=892.5,-690.5,959,192.5,159.5,9 --viewall --autocenter --projection=p shelf.scad

renders/top.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="top"' --imgsize=$(IMGSIZE) --camera=892.5,-690.5,-941,192.5,159.5,9 --viewall --autocenter --projection=p shelf.scad

renders/pane.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="pane"' --imgsize=$(IMGSIZE) --camera=652,-290.75,1252,202,259.25,2 --viewall --autocenter --projection=p shelf.scad

clean:
	rm -f $(RENDERS) $(SVGS)
