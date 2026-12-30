OPENSCAD ?= openscad
IMGSIZE = 1200,900

# Python + build123d port (python/): uv resolves the pinned environment
# (python/pyproject.toml + uv.lock) on first use.
PY = uv run --quiet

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

PYRENDERS = renders/py-all.png \
            renders/py-side.png \
            renders/py-side-inner.png \
            renders/py-side-back.png \
            renders/py-bottom.png \
            renders/py-top.png \
            renders/py-pane.png \
            renders/py-assembly.png \
            renders/py-assembly-exploded.png

PYSVGS = renders/py-side-drawing.svg \
         renders/py-side-rear-drawing.svg \
         renders/py-deck-drawing.svg \
         renders/py-pane-drawing.svg

.PHONY: renders svg py-model py-test py-render py-drawings py-all py-view-export py-view py-view-watch py-serve py-serve-watch clean

renders: $(RENDERS)

svg: $(SVGS)

# Shop drawings: pure 2D line-work, so plain SVG export (no --render).
renders/%-drawing.svg: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="$*-drawing"' shelf.scad

# Net and assembly views render in preview mode so the flat material
# colors and labels show; the per-part technical views use CGAL --render.
renders/all.png: shelf.scad
	$(OPENSCAD) -o $@ --imgsize=$(IMGSIZE) --camera=397.5,290,3888,397.5,-97,9 --projection=p shelf.scad

renders/assembly.png: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="assembly"' --imgsize=$(IMGSIZE) --camera=-157.5,1859,1368.5,192.5,159,268.5 --viewall --autocenter --projection=p shelf.scad

renders/assembly-exploded.png: shelf.scad
	$(OPENSCAD) -o $@ -D 'part="assembly"' -D 'exploded=true' --imgsize=$(IMGSIZE) --camera=-207.5,2061.5,1643.5,192.5,161.5,343.5 --viewall --autocenter --projection=p shelf.scad

renders/side.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=-991,-640.5,1149.5,9,158.5,249.5 --projection=p shelf.scad

renders/side-inner.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=-1491,158.5,249.5,9,158.5,249.5 --viewall --autocenter --projection=o shelf.scad

renders/side-back.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' --imgsize=$(IMGSIZE) --camera=9,-500,464,9,0,464 --projection=p shelf.scad

renders/side-clean.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="side"' -D 'wall_mount=false' -D 'show_dowels=false' -D 'show_screws=false' --imgsize=$(IMGSIZE) --camera=-991,-640.5,1149.5,9,158.5,249.5 --projection=p shelf.scad

renders/bottom.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="bottom"' --imgsize=$(IMGSIZE) --camera=892.5,-690.5,959,192.5,159.5,9 --viewall --autocenter --projection=p shelf.scad

renders/top.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="top"' --imgsize=$(IMGSIZE) --camera=892.5,-690.5,-941,192.5,159.5,9 --viewall --autocenter --projection=p shelf.scad

renders/pane.png: shelf.scad
	$(OPENSCAD) --render -o $@ -D 'part="pane"' --imgsize=$(IMGSIZE) --camera=652,-290.75,1252,202,259.25,2 --viewall --autocenter --projection=p shelf.scad

# Python port: echo the cut list, run the pytest suite (guard firing +
# B-Rep geometry checks + echo parity against this model), render the PNG
# views (headless chromium), export the true-scale SVG shop drawings.
# The render and drawing scripts regenerate their full file set per run.
py-model:
	cd python && $(PY) python model.py

py-test:
	cd python && $(PY) python -m pytest test_model.py test_model_builder.py test_export_viewer.py test_model_steps.py test_server.py -q

py-render:
	cd python && $(PY) python render.py

py-drawings:
	cd python && $(PY) python drawings.py

# Live viewer: build/viewer/ holds one binary STL per named assembly
# body plus manifest.json, version.json and a copy of viewer/viewer.html;
# py-view serves it locally and opens the browser, py-view-watch
# re-exports on every save under python/ — the open page reloads itself
# via its version.json poll.
PYVIEW_PORT ?= 8642

py-view-export:
	cd python && $(PY) python export_viewer.py

py-view: py-view-export
	@fuser -k $(PYVIEW_PORT)/tcp >/dev/null 2>&1 || true
	@nohup python3 -m http.server $(PYVIEW_PORT) -d build/viewer >/dev/null 2>&1 &
	@sleep 0.5
	@xdg-open http://localhost:$(PYVIEW_PORT)/viewer.html

py-view-watch:
	while true; do inotifywait -q -e close_write -e moved_to python; $(MAKE) py-view-export; done

# Construction server: serves the model on demand — the manifest, the
# per-part step meshes and the SVG sheets straight from a FastAPI app
# that builds the model in-process; no static exports. The page it
# serves polls /api/version and reloads itself on every rebuild.
# py-serve-watch POSTs /api/reload on every save under python/, so
# parameter edits appear in the open tab (edits to server.py itself
# need a restart — the reload endpoint re-imports the model modules,
# not the server). Both viewer servers share PYVIEW_PORT: whichever
# started last holds it.
py-serve:
	@fuser -k $(PYVIEW_PORT)/tcp >/dev/null 2>&1 || true
	@cd python && nohup $(PY) python -m uvicorn server:app \
		--host 127.0.0.1 --port $(PYVIEW_PORT) >/dev/null 2>&1 &
	@sleep 2
	@xdg-open http://localhost:$(PYVIEW_PORT)/

py-serve-watch: py-serve
	while true; do inotifywait -q -e close_write -e moved_to python; \
		curl -s -X POST http://localhost:$(PYVIEW_PORT)/api/reload >/dev/null; done

py-all: py-model py-test py-render py-drawings

clean:
	rm -f $(RENDERS) $(SVGS) $(PYRENDERS) $(PYSVGS)
	rm -rf build
