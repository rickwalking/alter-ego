"""One CI job runs its part of the tests in several workers and loses none.

Feature: a part of the backend tests uses every CPU
  Scenario: the workers of all parts together have every share once
  Scenario: the shares follow the measured seconds
  Scenario: a part passes when every worker passes
  Scenario: a broken test in one worker fails the part
  Scenario: a worker without tests fails the part
  Scenario: a worker without coverage fails the part
  Scenario: every worker has its own database
  Scenario: a part that does not exist is refused by the workers
  Scenario: the seconds of a test file are read from the CI logs
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from scripts.ci import test_shard, test_times, test_workers

PARTS = 4
CPUS = 4
URL = "postgresql+asyncpg://test:test@localhost:5432/rag_test"
PASSING = "def test_ok():\n    assert True\n"
BROKEN = "def test_broken():\n    assert 'seeded' == 'failure'\n"
WRITES_COVERAGE = (
    "import os, pathlib\n"
    "def pytest_sessionfinish():\n"
    "    pathlib.Path(os.environ['COVERAGE_FILE']).touch()\n"
    "def pytest_report_header():\n"
    "    return 'database ' + os.environ['DATABASE_URL']\n"
)
LOG = """\
\ufeff2026-12-28T20:00:00.0000000Z [1] collected 2 items
2026-12-28T20:00:01.0000000Z [2] collected 1 items
2026-12-28T20:00:02.5000000Z [1] tests/unit/test_a.py::test_one PASSED [ 50%]
2026-12-28T20:00:03.0000000Z [2] tests/unit/test_b.py::test_two[x y] SKIPPED (no)
2026-12-28T20:00:04.0000000Z [1] tests/unit/test_a.py::test_three PASSED [100%]
2026-12-28T20:00:09.0000000Z [1] 2 passed in 4.00s
"""


def _run_part(
    folder: Path, monkeypatch: pytest.MonkeyPatch, *files: str, conftest: str
) -> int:
    """Run part 1/1 with one worker per file; only the database is made up."""
    monkeypatch.chdir(folder)
    monkeypatch.setenv("DATABASE_URL", URL)
    (folder / "conftest.py").write_text(conftest, encoding="utf-8")
    for number, text in enumerate(files, start=1):
        (folder / f"test_{number}.py").write_text(text, encoding="utf-8")

    async def database(url: str, worker: test_workers.Worker) -> str:
        return f"{url}_{worker.number}"

    async def share(worker: test_workers.Worker) -> list[str]:
        return [f"test_{worker.number}.py"]

    monkeypatch.setattr(test_workers, "_create_database", database)
    monkeypatch.setattr(test_workers, "_files", share)
    monkeypatch.setattr(test_workers, "_PYTEST", test_workers._PYTEST[:4])
    monkeypatch.setattr(test_workers.os, "cpu_count", lambda: len(files))
    return test_workers.main(["1/1"])


# Scenario: the workers of all parts together have every share once
def test_the_shares_are_the_whole_suite() -> None:
    shares = [
        worker.share
        for part in range(1, PARTS + 1)
        for worker in test_workers.plan(part, PARTS, CPUS)
    ]

    total = PARTS * CPUS
    assert shares == [f"{number}/{total}" for number in range(1, total + 1)]


# Scenario: the shares follow the measured seconds
def test_the_shares_follow_the_measured_seconds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests = tmp_path / "tests" / "integration"
    tests.mkdir(parents=True)
    for name in ("a", "b", "c", "new"):
        (tests / f"test_{name}.py").write_text(PASSING, encoding="utf-8")
    measured = tmp_path / "seconds.json"
    paths = {name: f"tests/integration/test_{name}.py" for name in ("a", "b", "c")}
    measured.write_text(
        json.dumps({paths["a"]: 9, paths["b"]: 5, paths["c"]: 3}), encoding="utf-8"
    )
    monkeypatch.setattr(test_shard, "_MEASURED", measured)

    assert test_shard.split(tmp_path, 2) == [
        [paths["a"]],
        [paths["b"], paths["c"], "tests/integration/test_new.py"],
    ]


# Scenario: a part passes when every worker passes
# Scenario: every worker has its own database
def test_a_part_passes_when_every_worker_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code = _run_part(tmp_path, monkeypatch, PASSING, PASSING, conftest=WRITES_COVERAGE)

    printed = capsys.readouterr().out
    assert code == 0, printed
    assert re.findall(r"^\[(\d)\] database (\S+)$", printed, re.MULTILINE) in (
        [("1", f"{URL}_1"), ("2", f"{URL}_2")],
        [("2", f"{URL}_2"), ("1", f"{URL}_1")],
    )


# Scenario: a broken test in one worker fails the part
# Scenario: a worker without tests fails the part
@pytest.mark.parametrize(("second", "exit_code"), [(BROKEN, 1), ("", 5)])
def test_one_bad_worker_fails_the_part(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    second: str,
    exit_code: int,
) -> None:
    code = _run_part(tmp_path, monkeypatch, PASSING, second, conftest=WRITES_COVERAGE)

    printed = capsys.readouterr().out
    assert code == 1
    assert "[1] share 1/2: pytest exit code 0" in printed
    assert f"[2] share 2/2: pytest exit code {exit_code}" in printed


# Scenario: a worker without coverage fails the part
def test_a_worker_without_coverage_fails_the_part(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _run_part(tmp_path, monkeypatch, PASSING, conftest="") == 1


# Scenario: a part that does not exist is refused by the workers
@pytest.mark.parametrize("args", [["0/4"], ["5/4"], ["4"], []])
def test_a_part_that_does_not_exist_is_refused(args: list[str]) -> None:
    assert test_workers.main(args) == test_workers._EXIT_USAGE


# Scenario: the seconds of a test file are read from the CI logs
def test_the_seconds_are_read_from_the_logs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "job.log"
    log.write_text(LOG, encoding="utf-8")

    assert test_times.main([]) == test_times._EXIT_USAGE
    assert test_times.main([str(log)]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "tests/unit/test_a.py": 4.0,
        "tests/unit/test_b.py": 2.0,
    }
