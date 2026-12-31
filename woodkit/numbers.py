"""The artifacts' number language.

The echo's console text and the sheet labels format every number
through fmt — the shortest form — so a bench number reads the same in
the terminal, on the drawings, and in the build document's echoed
references.
"""

import re

_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def fmt(v) -> str:
    """Shortest-form number."""
    return f"{v:.6g}"


def tokens(texts) -> set[str]:
    """Every number token in the given strings."""
    out = set()
    for text in texts:
        out.update(_NUMBER.findall(text))
    return out
