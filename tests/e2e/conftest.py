"""The e2e fixtures: a real server, a real browser, one page per module.

The suite runs through `make e2e`; a default pytest run ignores
tests/e2e entirely (pyproject.toml's addopts) because it needs a
browser. The server boots in-process on a free port — the same
uvicorn wiring `make serve` runs and tests/test_server.py established
— and the page it serves is driven in headless chromium through
playwright.

Each test module is one scripted session through one area of the
viewer: the module-scoped page boots once (the autouse `booted`
fixture navigates and waits for the model), and the tests then read in
definition order — later tests may lean on state earlier ones built,
like the session scripts this suite ports. The page's console is
guarded for the whole session: the teardown fails if the page ever
logged an error, so every module carries the zero-console-errors
guarantee on its own.

Where chromium is not installed the suite skips with the install line
(the same semantics as the assembly.png pin in tests/test_render.py);
CI installs the browser, so the suite runs there on every push.
"""

import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright import sync_api

from viewer import server


def _chromium_executable() -> Path | None:
    """The playwright chromium binary, or None when not installed."""
    with sync_api.sync_playwright() as p:
        path = Path(p.chromium.executable_path)
    return path if path.exists() else None


@pytest.fixture(scope="session")
def base_url():
    """The construction server on a free port: the same app object
    `uvicorn viewer.server:app` serves, lifespan included, so the
    Store builds once per session and every module hits a warm server."""
    config = uvicorn.Config(server.app, host="127.0.0.1", port=0, log_level="warning")
    srv = uvicorn.Server(config)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    deadline = time.time() + 300
    while not srv.started and time.time() < deadline:
        time.sleep(0.1)
    assert srv.started, "server did not start"
    port = srv.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    thread.join(timeout=30)


@pytest.fixture(scope="session")
def context():
    """One browser context for the whole run. The viewer loads Lit and
    three.js from CDN at runtime; the context's HTTP cache serves
    those modules to every later page, so the CDN is fetched once per
    run instead of once per module."""
    if _chromium_executable() is None:
        pytest.skip(
            "headless chromium is not installed — "
            "`uv run python -m playwright install chromium` once; "
            "CI installs it",
        )
    with sync_api.sync_playwright() as pw:
        browser = pw.chromium.launch()
        yield browser.new_context()
        browser.close()


@pytest.fixture(scope="session")
def shots(tmp_path_factory):
    """Diagnostic screenshots (the boot-pose probe, the blowout guard)
    under pytest's tmp tree — failure messages name the path."""
    return tmp_path_factory.mktemp("e2e")


@pytest.fixture(scope="module")
def page(context):
    """A fresh page per module, its console guarded for the session:
    the teardown fails if the page logged an error at any point."""
    page = context.new_page()
    page.set_viewport_size({"width": 1280, "height": 900})
    errors: list[str] = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    yield page
    assert not errors, "the page logged console errors: " + "; ".join(errors[:4])
    page.close()


@pytest.fixture(autouse=True, scope="module")
def booted(page, base_url):
    """Navigate to the viewer and wait for the model — the manifest,
    the meshes and the status line all up — before the first test."""
    page.goto(base_url, timeout=60000)
    page.wait_for_function(
        "document.querySelector('shelf-viewer').status.includes('parts, version')",
        timeout=60000,
    )
