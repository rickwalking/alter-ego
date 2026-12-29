#!/usr/bin/env python3
"""Split the backend test files into balanced parts for parallel CI jobs.

Usage (from anywhere): ``python3 scripts/ci/test_shard.py 2/4`` prints the test
files of part 2 of 4, one per line, relative to ``backend/``.

Every test file lands in exactly one part, and the split depends only on the
files in the tree, so parallel jobs agree on it without sharing anything. The
heaviest files are placed first, each into the lightest part so far.

A file weighs the seconds it took on a CI runner (``test_seconds.json``, written
by ``test_times.py``). A file that is not listed there is short or new: its tests
are counted and weigh ``_UNIT_SECONDS`` each, or ``_INTEGRATION_SECONDS`` under
``tests/integration``, where many tests build an app and a schema.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[2] / "backend"
_PATTERNS = ("test_*.py", "*_test.py")
_TEST = re.compile(r"^\s*(?:async )?def test_", re.MULTILINE)
_MEASURED = Path(__file__).resolve().with_name("test_seconds.json")
_UNIT_SECONDS = 0.02
_INTEGRATION_SECONDS = 0.5
_SPEC = re.compile(r"(\d+)/(\d+)")
_EXIT_USAGE = 2


def test_files(backend: Path) -> list[str]:
    """Every file pytest collects under ``tests``, relative to ``backend``."""
    found = {p for pattern in _PATTERNS for p in (backend / "tests").rglob(pattern)}
    return sorted(p.relative_to(backend).as_posix() for p in found)


def _estimate(backend: Path, name: str) -> float:
    count = len(_TEST.findall((backend / name).read_text(encoding="utf-8")))
    slow = name.startswith("tests/integration/")
    return (1 + count) * (_INTEGRATION_SECONDS if slow else _UNIT_SECONDS)


def split(backend: Path, parts: int) -> list[list[str]]:
    """The test files in ``parts`` groups of about equal weight."""
    measured: dict[str, float] = json.loads(_MEASURED.read_text(encoding="utf-8"))
    weights = {
        name: measured.get(name) or _estimate(backend, name)
        for name in test_files(backend)
    }
    groups: list[list[str]] = [[] for _ in range(parts)]
    loads = [0.0] * parts
    for name in sorted(weights, key=lambda one: (-weights[one], one)):
        lightest = loads.index(min(loads))
        groups[lightest].append(name)
        loads[lightest] += weights[name]
    return [sorted(group) for group in groups]


def main(argv: list[str]) -> int:
    """Print the files of the part named on the command line."""
    match = _SPEC.fullmatch(argv[0]) if len(argv) == 1 else None
    if match is None or not 1 <= int(match[1]) <= int(match[2]):
        print("usage: test_shard.py <part>/<parts>, e.g. 2/4", file=sys.stderr)
        return _EXIT_USAGE
    print("\n".join(split(_BACKEND, int(match[2]))[int(match[1]) - 1]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
