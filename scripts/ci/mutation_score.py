#!/usr/bin/env python3
"""Compute the mutation score from one or more mutmut stats files.

Usage: ``mutation_score.py <threshold> <stats.json> [<stats.json> ...]``

One file is a whole run. Several files are the parts of a split run: each part
generates every mutant but tests only its own, so the parts must name the same
total and together have a result for every mutant. A mutant that no part tested,
or that two parts tested, fails the gate instead of moving the score.

Score = killed / (killed + survived + timeout + suspicious). Mutants that were
skipped, crashed the interpreter or have no test are left out.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SCORED = ("killed", "survived", "timeout", "suspicious")
_UNSCORED = ("no_tests", "skipped", "segfault", "check_was_interrupted_by_user")
_TOTAL = "total"
_MIN_ARGS = 2
_EXIT_USAGE = 2


def combine(parts: list[dict[str, int]]) -> dict[str, int]:
    """The summed counts, or ``ValueError`` when the parts do not fit together."""
    totals = {part[_TOTAL] for part in parts}
    if len(totals) != 1:
        raise ValueError(f"the parts disagree on the mutants: {sorted(totals)}")
    keys = _SCORED + _UNSCORED
    summed = {key: sum(part.get(key, 0) for part in parts) for key in keys}
    tested, total = sum(summed.values()), totals.pop()
    if tested != total:
        raise ValueError(f"{tested} results for {total} mutants")
    return summed


def score(counts: dict[str, int]) -> float:
    """The percentage of tested mutants that a test killed; 0 when none ran."""
    tested = sum(counts[key] for key in _SCORED)
    return round(counts["killed"] / tested * 100, 2) if tested else 0.0


def main(argv: list[str]) -> int:
    """Print the score and return 1 when it is below the threshold."""
    if len(argv) < _MIN_ARGS:
        print("usage: mutation_score.py <threshold> <stats.json> ...", file=sys.stderr)
        return _EXIT_USAGE
    try:
        counts = combine([json.loads(Path(name).read_text()) for name in argv[1:]])
    except ValueError as error:
        print(f"FAIL: incomplete mutation run: {error}.", file=sys.stderr)
        return 1
    result = score(counts)
    print(f"Mutants: {counts}")
    print(f"Mutation score: {result}% (threshold: {argv[0]}%)")
    return 0 if result >= float(argv[0]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
