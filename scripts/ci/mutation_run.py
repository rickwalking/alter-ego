#!/usr/bin/env python3
"""Run mutmut with its two whole-suite passes spread over the CPUs.

Usage, from ``backend/``: ``python -P ../scripts/ci/mutation_run.py run [NAME ...]``.
The arguments are those of ``mutmut``.

Before it tests a mutant, mutmut runs the whole suite twice in one process: once
to learn which tests reach which function, once to see that the suite passes
without a mutation. ``ParallelRunner`` makes the same two passes over the same
tests with one process per test file, as many at a time as there are CPUs.

Each process reports the tests it started. A pass fails when a test fails, when
a process dies, or when the tests that started are not exactly the tests that
pytest collects, so a lost file cannot go unseen.
"""

from __future__ import annotations

import asyncio
import gc
import json
import os
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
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
_SLOW = "tests/integration/"


@dataclass(eq=False)
class Report:
    """What one process ran and learned."""

    started: list[str] = field(default_factory=list)
    durations: dict[str, float] = field(default_factory=dict)
    reached: dict[str, list[str]] = field(default_factory=dict)

    def pytest_runtest_logstart(self, nodeid: str) -> None:
        """Note a test as it starts; pytest calls this on its plugins."""
        self.started.append(nodeid)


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


def files_slowest_first(node_ids: Iterable[str]) -> list[str]:
    """The test files, likely slowest first, so that none is left for the end."""
    counts = Counter(node_id.split("::", 1)[0] for node_id in node_ids)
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

    def __init__(self) -> None:
        super().__init__()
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
        run = super().run_stats
        reports = self._spread(lambda files: int(run(tests=files)))
        for report in reports:
            mutmut.duration_by_test.update(report.durations)
            for function, names in report.reached.items():
                mutmut.tests_by_mangled_function_name[function] |= set(names)
        return _PASSED if reports else _FAILED

    def run_tests(self, *, mutant_name: str | None, tests: Iterable[str]) -> int:
        """Run the tests of one mutant, or the whole suite without a mutation."""
        run = super().run_tests
        if tests or mutant_name is not None:
            return int(run(mutant_name=mutant_name, tests=tests))
        reports = self._spread(lambda files: int(run(mutant_name=None, tests=files)))
        return _PASSED if reports else _FAILED

    def _spread(self, one_pass: Callable[[list[str]], int]) -> list[Report]:
        """The report of every test file, or nothing when the pass failed.

        Collecting here first also imports the application once, so that no
        process has to do it again. Freezing it keeps it out of the garbage
        collections that end every pytest run, which cost more than most files.
        """
        self._expected = self._expected or self._collect()
        if not self._expected:
            return []
        gc.freeze()

        def work(job: Job) -> None:
            _redirect_output(job.log)
            _forget_the_event_loop()
            self._report = Report()
            code = one_pass([job.name])
            if code not in _FINE:
                sys.exit(code)
            self._report.durations = dict(mutmut.duration_by_test)
            self._report.reached = {
                function: sorted(names)
                for function, names in mutmut.tests_by_mangled_function_name.items()
            }
            job.report.write_text(json.dumps(vars(self._report)), encoding="utf-8")

        with tempfile.TemporaryDirectory() as folder:
            names = files_slowest_first(self._expected)
            jobs = [Job(name, Path(folder), n) for n, name in enumerate(names)]
            if not run_jobs(jobs, work):
                return []
            texts = [job.report.read_text(encoding="utf-8") for job in jobs]
        reports = [Report(**json.loads(text)) for text in texts]
        return reports if same_tests(reports, self._expected) else []

    def _collect(self) -> set[str]:
        try:
            return set(self.list_all_tests().ids)
        except mutmut_main.CollectTestsFailedException:
            print("FAILED: pytest could not collect the tests")
            return set()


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


if __name__ == "__main__":
    mutmut_main.PytestRunner = ParallelRunner
    mutmut_main.cli()
