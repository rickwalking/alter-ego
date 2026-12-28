"""The longest jobs may use a faster runner; without one nothing changes.

Feature: an optional faster runner beside GitHub's machines
  Scenario: without the variable every job runs where it ran before
  Scenario: with the variable only the longest jobs of our own branches move
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[4] / ".github" / "workflows"
FILES = ("ci-gate.yml", "backend-quality-gates.yml", "frontend-quality-gates.yml")
CHOICE = re.compile(
    r"\$\{\{ !github\.event\.pull_request\.head\.repo\.fork"
    r" && vars\.CI_FAST_RUNNER \|\| '(?P<default>[^']+)' \}\}"
)
FAST = "fast-label"
LATEST = "ubuntu-latest"
PINNED = "ubuntu-24.04"
LONGEST = {"test-part": PINNED, "mutation-part": LATEST}


def _runner(written: str, *, variable: str, fork: bool) -> str:
    """The label GitHub picks: ``a && b || c`` keeps the first value that is set."""
    choice = CHOICE.fullmatch(written)
    if choice is None:
        return written
    return (not fork and variable) or choice["default"]


def _runners(*, variable: str, fork: bool) -> dict[str, str]:
    """The label of every job that has one, by job."""
    jobs = {
        name: job
        for file in FILES
        for name, job in yaml.safe_load((WORKFLOWS / file).read_text())["jobs"].items()
    }
    return {
        name: _runner(job["runs-on"], variable=variable, fork=fork)
        for name, job in jobs.items()
        if "runs-on" in job
    }


# Scenario: without the variable every job runs where it ran before
@pytest.mark.parametrize(("variable", "fork"), [("", False), ("", True), (FAST, True)])
def test_the_default_is_githubs_machine(variable: str, fork: bool) -> None:
    runners = _runners(variable=variable, fork=fork)

    assert set(runners.values()) == {LATEST, PINNED}
    assert runners.items() >= LONGEST.items()


# Scenario: with the variable only the longest jobs of our own branches move
def test_only_the_longest_jobs_move() -> None:
    moved = {
        name
        for name, label in _runners(variable=FAST, fork=False).items()
        if label == FAST
    }

    assert moved == set(LONGEST)
