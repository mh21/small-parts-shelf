"""Narrow-viewport readability: at 420 px the view selector's four
options and the Drawings section's sheet radios stay in bounds and
readable — nothing overflows the sidebar, nothing wraps out of reach.
"""

from harness import click_view

NARROW = """
() => {
  const s = document.querySelector('shelf-viewer').renderRoot
    .querySelector('part-sidebar');
  const sb = s.getBoundingClientRect();
  const inBounds = (r) => r.width > 40 && r.height >= 15 && r.height < 30
    && r.left >= sb.left && r.right <= sb.right;
  const btns = [...s.renderRoot.querySelectorAll('#viewsel button')];
  return {count: btns.length, labels: btns.map(b => b.textContent),
          inBounds: btns.every(b => inBounds(b.getBoundingClientRect())),
          overflow: s.scrollWidth <= s.clientWidth};
}
"""

SHEETS_NARROW = """
() => {
  const s = document.querySelector('shelf-viewer').renderRoot
    .querySelector('part-sidebar');
  const sb = s.getBoundingClientRect();
  const labels = [...s.renderRoot.querySelectorAll('#sheets label')];
  const inBounds = labels.every(l => {
    const r = l.getBoundingClientRect();
    return r.width > 40 && r.height >= 15 && r.height < 30
           && r.left >= sb.left && r.right <= sb.right;
  });
  return {count: labels.length,
          values: [...s.renderRoot.querySelectorAll('#sheets input')]
            .map(i => i.value),
          inBounds, overflow: s.scrollWidth <= s.clientWidth};
}
"""


def test_view_selector_readable_at_narrow_width(page):
    page.set_viewport_size({"width": 420, "height": 800})
    page.wait_for_timeout(300)
    narrow = page.evaluate(NARROW)
    assert narrow["count"] == 4, str(narrow)
    assert narrow["labels"] == ["Assembly", "Exploded", "Part", "Drawings"], str(
        narrow
    )
    assert narrow["inBounds"], str(narrow)
    assert narrow["overflow"], str(narrow)


def test_sheet_radios_readable_in_drawings_at_narrow_width(page):
    page.set_viewport_size({"width": 420, "height": 800})
    click_view(page, "Drawings")
    page.wait_for_timeout(300)
    narrow = page.evaluate(SHEETS_NARROW)
    assert narrow["count"] == 4, str(narrow)
    assert narrow["values"] == ["side", "side-rear", "deck", "pane"], str(narrow)
    assert narrow["inBounds"], str(narrow)
    assert narrow["overflow"], str(narrow)
