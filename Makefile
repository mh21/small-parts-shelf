# The Python model: uv resolves the pinned environment (pyproject.toml
# + uv.lock) on first use. The render step needs a headless browser —
# `uv run python -m playwright install chromium` once.
PY = uv run --quiet
PORT ?= 8642

.PHONY: echo test e2e drawings render serve

# The cut list, routing pass table and wall-screw positions — the
# numbers the model recomputes from its parameters; trust this, not
# any written-out list.
echo:
	$(PY) python -m shelf.model

# The self-contained suite: guard firing proofs, B-Rep geometry checks,
# the construction-model contract, the server, the drawing stability —
# nothing beyond the pinned dependencies (no OpenSCAD, no browser).
test:
	$(PY) python -m pytest -q

# The viewer's end-to-end suite (tests/e2e/): boots the construction
# server in-process and drives the served page in headless chromium —
# the four views, the step browser, reload preservation, the lighting
# rig, the boot pose, narrow-viewport readability. Needs the same
# browser the render step needs (`uv run python -m playwright install
# chromium` once). pyproject.toml's addopts keeps this directory out
# of `make test`, which stays browser-free; the -o here clears that
# ignore for the explicit run.
e2e:
	$(PY) python -m pytest -q -o addopts= -ra tests/e2e

# The four true-scale shop drawings into drawings/ (committed
# artifacts; the suite pins them by element set).
drawings:
	$(PY) python -m shelf.drawings

# The README picture: the assembly at the viewer's boot pose, written
# to assembly.png at the repo root.
render:
	$(PY) python -m shelf.render

# The construction server: builds the model in-process and serves the
# manifest, the per-part step meshes, the SVG sheets and the viewer
# page. The page polls /api/version every 2 s, and the poll is the file
# watcher: a save that changes shelf/model.py or shelf/steps.py
# rebuilds inside the poll — the open tab updates within one cycle.
# POST /api/reload is the manual force-rebuild; edits to the server
# itself or the woodkit machinery need a restart (the reload path
# re-imports the model modules, not the server or the kit).
serve:
	@fuser -k $(PORT)/tcp >/dev/null 2>&1 || true
	@nohup $(PY) python -m uvicorn viewer.server:app \
		--host 127.0.0.1 --port $(PORT) >/dev/null 2>&1 &
	@sleep 2
	@xdg-open http://localhost:$(PORT)/
