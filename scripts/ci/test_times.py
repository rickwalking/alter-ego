#!/usr/bin/env python3
"""Measure how long each backend test file takes, from the logs of CI test jobs.

Usage: ``python3 scripts/ci/test_times.py LOG [LOG ...] > scripts/ci/test_seconds.json``

A log is what ``gh api repos/OWNER/REPO/actions/jobs/ID/logs`` prints for one
``backend / Tests`` job. A test took the time between its own line and the line
of the test before it in the same worker. When a file is in several logs, the
median counts. Files under a second are left out: ``test_shard.py`` estimates
them. The numbers only balance the parallel jobs; a stale or missing one makes a
job slower and never drops a test.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

_LINE = re.compile(
    r"\ufeff?(?P<time>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6})\d*Z "
    r"(?P<worker>\[\d+\] )?"
    r"(?:collected \d+ items|(?P<file>tests/[^:\s]+\.py)::.* (?:PASSED|SKIPPED)\b)"
)
_SHORTEST = 1.0
_EXIT_USAGE = 2


def seconds_per_file(log: str) -> dict[str, float]:
    """The seconds each test file took in one log."""
    seconds: dict[str, float] = defaultdict(float)
    last: dict[str | None, datetime] = {}
    for line in log.splitlines():
        match = _LINE.match(line)
        if match is None:
            continue
        now, worker = datetime.fromisoformat(match["time"]), match["worker"]
        if match["file"] and worker in last:
            seconds[match["file"]] += (now - last[worker]).total_seconds()
        last[worker] = now
    return dict(seconds)


def main(argv: list[str]) -> int:
    """Print the median seconds of every file that takes a second or more."""
    if not argv:
        print("usage: test_times.py LOG [LOG ...]", file=sys.stderr)
        return _EXIT_USAGE
    samples: dict[str, list[float]] = defaultdict(list)
    for name in argv:
        text = Path(name).read_text(encoding="utf-8", errors="replace")
        for file, seconds in seconds_per_file(text).items():
            samples[file].append(seconds)
    medians = {file: round(statistics.median(s), 1) for file, s in samples.items()}
    slow = {file: s for file, s in sorted(medians.items()) if s >= _SHORTEST}
    print(json.dumps(slow, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
