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

.PHONY: renders clean

renders: $(RENDERS)

# Net and assembly views render in preview mode so the flat material
# colors and labels show; the per-part technical views use CGAL --render.
renders/all.png: shelf.scad
	$(OPENSCAD) -o $@ --imgsize=$(IMGSIZE) --camera=408.5,306,3888,408.5,-101,9 --projection=p shelf.scad

renders/assembly.png: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="assembly"' --imgsize=$(IMGSIZE) --camera=-152,1859,1356,198,159,256 --viewall --autocenter --projection=p shelf.scad

renders/assembly-exploded.png: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="assembly"' -D 'exploded=true' --imgsize=$(IMGSIZE) --camera=-202,2061.5,1631,198,161.5,321 --viewall --autocenter --projection=p shelf.scad

renders/side.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=-991,-640.5,1156,9,159.5,256 --projection=p shelf.scad

renders/side-inner.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=-1491,159.5,256,9,159.5,256 --viewall --autocenter --projection=o shelf.scad

renders/side-back.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=9,-500,490,9,0,490 --projection=p shelf.scad

renders/side-clean.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' -D 'wall_mount=false' -D 'show_dowels=false' -D 'show_screws=false' --imgsize=$(IMGSIZE) --camera=-991,-640.5,1156,9,159.5,256 --projection=p shelf.scad

renders/bottom.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="bottom"' --imgsize=$(IMGSIZE) --camera=898,-690.5,959,198,159.5,9 --viewall --autocenter --projection=p shelf.scad

renders/top.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="top"' --imgsize=$(IMGSIZE) --camera=898,-690.5,-941,198,159.5,9 --viewall --autocenter --projection=p shelf.scad

renders/pane.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="pane"' --imgsize=$(IMGSIZE) --camera=656.5,-304.25,1252,206.5,245.75,2 --viewall --autocenter --projection=p shelf.scad

clean:
	rm -f $(RENDERS)
