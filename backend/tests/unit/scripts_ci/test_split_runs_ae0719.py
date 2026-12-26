"""The scripts that split the tests and the mutation run lose nothing.

Feature: CI splits long runs into parts
  Scenario: every test file is in exactly one part
  Scenario: a part that does not exist is refused
  Scenario: the score of the parts is the score of the whole run
  Scenario: a mutant without a result fails the gate
  Scenario: a mutant tested twice fails the gate
  Scenario: a score below the threshold fails the gate
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[3]
SCRIPTS = BACKEND.parent / "scripts" / "ci"
PARTS = 4
EXIT_USAGE = 2
FIRST = {"killed": 70, "survived": 8, "timeout": 2, "no_tests": 1, "segfault": 1}
SECOND = {"killed": 14, "survived": 2, "suspicious": 1, "timeout": 0, "skipped": 1}
TOTAL = 100


def _run(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _score(tmp_path: Path, threshold: str, *parts: dict[str, int]) -> tuple[int, str]:
    files = [tmp_path / f"{number}.json" for number in range(len(parts))]
    for file, part in zip(files, parts, strict=True):
        file.write_text(json.dumps({"total": TOTAL, **part}), encoding="utf-8")
    result = _run("mutation_score.py", threshold, *map(str, files))
    return result.returncode, result.stdout + result.stderr


# Scenario: every test file is in exactly one part
def test_every_test_file_is_in_exactly_one_part() -> None:
    listed = [
        name
        for part in range(1, PARTS + 1)
        for name in _run("test_shard.py", f"{part}/{PARTS}").stdout.split()
    ]
    on_disk = {
        path.relative_to(BACKEND).as_posix()
        for path in (BACKEND / "tests").rglob("test_*.py")
    }

    assert len(listed) == len(set(listed))
    assert set(listed) == on_disk


# Scenario: a part that does not exist is refused
@pytest.mark.parametrize("spec", ["0/4", "5/4", "4", "a/b", ""])
def test_a_part_that_does_not_exist_is_refused(spec: str) -> None:
    result = _run("test_shard.py", spec)

    assert (result.returncode, result.stdout) == (EXIT_USAGE, "")


# Scenario: the score of the parts is the score of the whole run
def test_the_parts_score_as_one_run(tmp_path: Path) -> None:
    code, output = _score(tmp_path, "75", FIRST, SECOND)

    assert code == 0, output
    assert "Mutation score: 86.6%" in output


# Scenario: a mutant without a result fails the gate
def test_a_missing_part_fails(tmp_path: Path) -> None:
    code, output = _score(tmp_path, "0", FIRST)

    assert code == 1
    assert "82 results for 100 mutants" in output


# Scenario: a mutant tested twice fails the gate
def test_a_part_counted_twice_fails(tmp_path: Path) -> None:
    code, output = _score(tmp_path, "0", FIRST, SECOND, SECOND)

    assert code == 1
    assert "118 results for 100 mutants" in output


# Scenario: a score below the threshold fails the gate
def test_a_low_score_fails(tmp_path: Path) -> None:
    code, output = _score(tmp_path, "86.7", FIRST, SECOND)

    assert code == 1, output
