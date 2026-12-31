"""The parameter-contract runners.

A design's contract module (the shelf's is shelf/model.py) defines its
Params (a frozen dataclass), a pure derive() to a frozen Derived, and
check() as plain asserts — the measurement-first parametrics made
mechanical. This module holds the two runners that operate on any such
contract: with_overrides (a copy of the parameter record with fields
replaced — the override mechanism the firing tests and the variant
builds use) and checked (derive + check, the entry point every
consumer builds parts through; the design binds its own derive/check
into a one-line delegate).
"""

from dataclasses import replace


def with_overrides(p, **overrides):
    """A copy of p with fields replaced — the override mechanism."""
    return replace(p, **overrides)


def checked(p, derive, check):
    """derive + check: a design's entry point for building parts."""
    d = derive(p)
    check(p, d)
    return p, d
