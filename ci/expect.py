#!/usr/bin/env python3
"""Fail unless every NAME ACTUAL EXPECTED triple matches.

EXPECTED is a value or `a|b` alternatives; `*` means any non-empty value.
Used by action-surface.yml to assert an Action's outputs.
"""
from __future__ import annotations

import sys


def mismatches(triples: list[str]) -> list[str]:
    if not triples or len(triples) % 3:
        raise SystemExit("usage: expect.py NAME ACTUAL EXPECTED [NAME ACTUAL EXPECTED ...]")
    errors = []
    for name, actual, expected in zip(*[iter(triples)] * 3):
        ok = bool(actual) if expected == "*" else actual in expected.split("|")
        print(f"{'ok  ' if ok else 'FAIL'} {name} = {actual!r}" + ("" if ok else f", expected {expected!r}"))
        if not ok:
            errors.append(name)
    return errors


if __name__ == "__main__":
    sys.exit(1 if mismatches(sys.argv[1:]) else 0)
