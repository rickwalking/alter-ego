#!/usr/bin/env python3
"""Run mutmut with its two whole-suite passes spread over CPUs and CI jobs.

From ``backend/``, with ``python -P ../scripts/ci/mutation_run.py``:

``run [NAME ...]``
    ``mutmut run``. Before it tests a mutant, mutmut runs the whole suite twice in
    one process: once to learn which tests reach which function (statistics), once
    to see that the suite passes without a mutation (clean). ``ParallelRunner``
    makes the same passes with one process per test file, one file per CPU at a
    time.
``setup 2/4 FILE``
    Make both passes for one of four shares of the test files and write the result
    to ``FILE``. No mutant is tested.
``run`` with ``MUTATION_SETUP=DIR``
    Take the passes from the ``setup`` files in ``DIR`` instead of making them.

A pass counts only when every test that pytest collects here started exactly
once in it and every process ended well. So a broken test, a process that dies
and a share that is missing or doubled all fail the run.
"""

from __future__ import annotations

import asyncio
import gc
import json
import os
import re
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from multiprocessing import get_context
from multiprocessing.connection import wait
from multiprocessing.context import ForkProcess
from pathlib import Path

import mutmut
from mutmut import __main__ as mutmut_main

_FAILED = 1
_PASSED = 0
_NO_TESTS_LEFT = 5
_FINE = frozenset({_PASSED, _NO_TESTS_LEFT})
_EXIT_USAGE = 2
_SLOW = "tests/integration/"
_SETUP = "setup"
_SETUP_FOLDER = "MUTATION_SETUP"
_STATS = "stats"
_CLEAN = "clean"
_PHASE = "MUTANT_UNDER_TEST"
_SHARE = re.compile(r"([1-9]\d*)/([1-9]\d*)")
_BACKSLASHES = re.compile(r"\\+")

Pass = Callable[[list[str]], int]


def plain(node_id: str) -> str:
    """The test's name as its first collection spells it.

    pytest escapes a non-ASCII id again whenever the same process collects it
    again, so the same test gets more backslashes each time.
    """
    return _BACKSLASHES.sub(r"\\", node_id)


@dataclass(eq=False)
class Report:
    """What one process ran and learned."""

    started: list[str] = field(default_factory=list)
    durations: dict[str, float] = field(default_factory=dict)
    reached: dict[str, list[str]] = field(default_factory=dict)

    def pytest_runtest_logstart(self, nodeid: str) -> None:
        """Note a test as it starts; pytest calls this on its plugins."""
        self.started.append(plain(nodeid))

    def learn(self) -> None:
        """Take over what mutmut's statistics hold in this process."""
        self.durations = {
            plain(test): seconds for test, seconds in mutmut.duration_by_test.items()
        }
        self.reached = {
            function: sorted(map(plain, tests))
            for function, tests in mutmut.tests_by_mangled_function_name.items()
        }

    def teach(self) -> None:
        """Add this report to mutmut's statistics in this process."""
        mutmut.duration_by_test.update(self.durations)
        for function, tests in self.reached.items():
            mutmut.tests_by_mangled_function_name[function] |= set(tests)


@dataclass(frozen=True)
class Job:
    """One test file, its process, and where that process writes."""

    name: str
    folder: Path
    number: int

    @property
    def report(self) -> Path:
        """The file with the ``Report``."""
        return self.folder / f"{self.number}.json"

    @property
    def log(self) -> Path:
        """The file with everything the process printed."""
        return self.folder / f"{self.number}.log"


def file_of(node_id: str) -> str:
    """The test file a test is in."""
    return node_id.split("::", 1)[0]


def files_slowest_first(tests: Iterable[str]) -> list[str]:
    """The test files, likely slowest first, so that none is left for the end."""
    counts = Counter(map(file_of, tests))
    return sorted(
        counts, key=lambda one: (not one.startswith(_SLOW), -counts[one], one)
    )


def same_tests(reports: Iterable[Report], expected: set[str]) -> bool:
    """Whether every expected test started exactly once, and no other test did."""
    started = Counter(test for report in reports for test in report.started)
    wrong = sorted((started - Counter(expected)) + (Counter(expected) - started))
    if wrong:
        print(f"FAILED: {len(wrong)} tests did not run exactly once: {wrong[:5]}")
    return not wrong


def run_jobs(jobs: list[Job], work: Callable[[Job], None]) -> bool:
    """Run ``work`` for each job in its own process; stop at the first failure."""
    queue = list(jobs)
    running: dict[int, tuple[ForkProcess, Job]] = {}
    while queue or running:
        while queue and len(running) < (os.cpu_count() or 1):
            job = queue.pop(0)
            process = get_context("fork").Process(target=work, args=(job,))
            process.start()
            running[process.sentinel] = (process, job)
        for sentinel in wait(list(running)):
            process, job = running.pop(int(str(sentinel)))
            process.join()
            if process.exitcode != _PASSED or not job.report.exists():
                print(job.log.read_text(encoding="utf-8") if job.log.exists() else "")
                print(f"FAILED: {job.name} (exit code {process.exitcode})")
                for other, _ in running.values():
                    other.terminate()
                    other.join()
                return False
    return True


class ParallelRunner(mutmut_main.PytestRunner):
    """mutmut's pytest runner with parallel statistics and clean passes."""

    def __init__(self, setup: Path | None = None) -> None:
        super().__init__()
        folder = os.environ.get(_SETUP_FOLDER)
        self._setup = setup or (Path(folder) if folder else None)
        self._report: Report | None = None
        self._expected: set[str] = set()

    def execute_pytest(self, params: list[str], **kwargs: list[object]) -> int:
        """Run pytest; inside a parallel pass, also note the tests that start."""
        if self._report is not None:
            kwargs["plugins"] = [*kwargs.get("plugins", []), self._report]
        return int(super().execute_pytest(params, **kwargs))

    def run_stats(self, *, tests: Iterable[str]) -> int:
        """Learn which tests reach which function."""
        if tests:
            return int(super().run_stats(tests=tests))
        reports = self._reports(_STATS)
        for report in reports:
            report.teach()
        return _PASSED if reports else _FAILED

    def run_tests(self, *, mutant_name: str | None, tests: Iterable[str]) -> int:
        """Run the tests of one mutant, or the whole suite without a mutation."""
        if tests or mutant_name is not None:
            return int(super().run_tests(mutant_name=mutant_name, tests=tests))
        return _PASSED if self._reports(_CLEAN) else _FAILED

    def keep_share(self, part: int, parts: int) -> None:
        """Make the passes for one share of the test files only."""
        expected = self._collected()
        files = set(files_slowest_first(expected)[part - 1 :: parts])
        self._expected = {test for test in expected if file_of(test) in files}

    def spread(self, phase: str) -> list[Report]:
        """Make one pass here: the report of every file, or nothing if it failed."""
        one_pass: Pass = {
            _STATS: lambda files: int(
                super(ParallelRunner, self).run_stats(tests=files)
            ),
            _CLEAN: lambda files: int(
                super(ParallelRunner, self).run_tests(mutant_name=None, tests=files)
            ),
        }[phase]

        def work(job: Job) -> None:
            _redirect_output(job.log)
            _forget_the_event_loop()
            self._report = Report()
            code = one_pass([job.name])
            if code not in _FINE:
                sys.exit(code)
            if phase == _STATS:
                self._report.learn()
            job.report.write_text(json.dumps(asdict(self._report)), encoding="utf-8")

        with tempfile.TemporaryDirectory() as folder:
            names = files_slowest_first(self._collected())
            jobs = [Job(name, Path(folder), n) for n, name in enumerate(names)]
            if not jobs or not run_jobs(jobs, work):
                return []
            texts = [job.report.read_text(encoding="utf-8") for job in jobs]
        reports = [Report(**json.loads(text)) for text in texts]
        return reports if same_tests(reports, self._expected) else []

    def _reports(self, phase: str) -> list[Report]:
        """One pass, from the set-up jobs when there are any, else made here."""
        if self._setup is None:
            return self.spread(phase)
        expected = self._collected()
        texts = [
            file.read_text(encoding="utf-8") for file in self._setup.rglob("*.json")
        ]
        reports = [Report(**one) for text in texts for one in json.loads(text)[phase]]
        return reports if expected and same_tests(reports, expected) else []

    def _collected(self) -> set[str]:
        """Every test of the run.

        Collecting them in this process also imports the application once, so that
        no later process has to. Freezing it keeps it out of the garbage collections
        that end every pytest run, which cost more than most test files.
        """
        if self._expected:
            return self._expected
        try:
            self._expected = set(map(plain, self.list_all_tests().ids))
        except mutmut_main.CollectTestsFailedException:
            print("FAILED: pytest could not collect the tests")
        gc.freeze()
        return self._expected


def _forget_the_event_loop() -> None:
    """Start like a process whose earlier tests used ``asyncio.run``.

    A fork resets asyncio, and then the first look for the current loop makes one
    that nobody closes. The whole suite has long passed that point when it ends; a
    process with one short file has not, and pytest fails it for the open loop.
    """
    asyncio.set_event_loop(None)


def _redirect_output(log: Path) -> None:
    """Send everything this process prints, also from C code, to ``log``."""
    sys.stdout.flush()
    sys.stderr.flush()
    target = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    os.dup2(target, 1)
    os.dup2(target, 2)


def _generate_mutants() -> None:
    """The first step of ``mutmut run``: the source with every mutant in it."""
    os.environ[_PHASE] = "mutant_generation"
    mutmut_main.ensure_config_loaded()
    Path("mutants").mkdir(exist_ok=True)
    mutmut_main.copy_src_dir()
    mutmut_main.copy_also_copy_files()
    mutmut_main.setup_source_paths()
    mutmut_main.create_mutants(os.cpu_count() or 1)


def set_up(share: str, target: Path) -> int:
    """Make both passes for one share of the tests and write them to ``target``."""
    match = _SHARE.fullmatch(share)
    if match is None or int(match[1]) > int(match[2]):
        print("usage: mutation_run.py setup <part>/<parts> <file>", file=sys.stderr)
        return _EXIT_USAGE
    _generate_mutants()
    runner = ParallelRunner()
    result: dict[str, list[dict[str, object]]] = {}
    os.environ[_PHASE] = _STATS
    runner.keep_share(int(match[1]), int(match[2]))
    for phase, value in ((_STATS, _STATS), (_CLEAN, "")):
        os.environ[_PHASE] = value
        reports = runner.spread(phase)
        if not reports:
            return _FAILED
        result[phase] = [asdict(report) for report in reports]
    target.write_text(json.dumps(result), encoding="utf-8")
    print(f"Share {share}: {len(runner._expected)} tests passed both passes.")
    return _PASSED


if __name__ == "__main__":
    if sys.argv[1:2] == [_SETUP]:
        sys.exit(set_up(sys.argv[2], Path(sys.argv[3])))
    mutmut_main.PytestRunner = ParallelRunner
    mutmut_main.cli()
