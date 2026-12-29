#!/usr/bin/env python3
"""Run one part of the backend tests with one pytest per CPU.

Usage, from ``backend/``: ``python -P ../scripts/ci/test_workers.py 2/4``.

The part is split again with ``test_shard.py``: with four CPUs, part 2 of 4 is
parts 5 to 8 of 16. Every worker gets its own Postgres database next to the one
in ``DATABASE_URL`` and leaves its coverage in ``coverage-part-<part>-<worker>``.
Its output is printed as it comes, with the worker's number in front.

All workers run to their end, so one log names every broken test. The exit code
is 1 when any worker failed, ran no test or left no coverage.
"""

from __future__ import annotations

import asyncio
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from subprocess import CalledProcessError

import asyncpg

_SPEC = re.compile(r"(\d+)/(\d+)")
_SHARD = Path(__file__).resolve().with_name("test_shard.py")
_PYTEST = (
    *(sys.executable, "-P", "-m", "pytest", "--durations=15"),
    *("--cov=rag_backend", "--cov-report="),
)
_DATABASE_URL = "DATABASE_URL"
_COVERAGE_FILE = "COVERAGE_FILE"
_DRIVER = "+asyncpg"
_LONGEST_LINE = 16 * 1024 * 1024
_EXIT_USAGE = 2


@dataclass(frozen=True)
class Worker:
    """One pytest process: its number, its share of the suite and its files."""

    number: int
    share: str
    coverage: Path


def plan(part: int, parts: int, cpus: int) -> list[Worker]:
    """The workers of one part; the parts together have every share once."""
    return [
        Worker(
            number=number,
            share=f"{(part - 1) * cpus + number}/{parts * cpus}",
            coverage=Path(f"coverage-part-{part}-{number}"),
        )
        for number in range(1, cpus + 1)
    ]


async def _create_database(url: str, worker: Worker) -> str:
    """The URL of a new, empty database for this worker."""
    own = f"{url}_{worker.number}"
    connection = await asyncpg.connect(url.replace(_DRIVER, "", 1))
    try:
        await connection.execute(f'CREATE DATABASE "{own.rsplit("/", 1)[1]}"')
    finally:
        await connection.close()
    return own


async def _files(worker: Worker) -> list[str]:
    process = await asyncio.create_subprocess_exec(
        sys.executable, str(_SHARD), worker.share, stdout=asyncio.subprocess.PIPE
    )
    listed, _ = await process.communicate()
    if process.returncode:
        raise CalledProcessError(process.returncode, worker.share)
    return listed.decode().split()


async def _run(worker: Worker, environment: Mapping[str, str]) -> bool:
    """Whether every test of this worker passed and its coverage is there."""
    files = await _files(worker)
    process = await asyncio.create_subprocess_exec(
        *_PYTEST,
        *files,
        env={**environment, _COVERAGE_FILE: str(worker.coverage)},
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        limit=_LONGEST_LINE,
    )
    if process.stdout is None:
        return False
    async for line in process.stdout:
        print(f"[{worker.number}] {line.decode(errors='replace')}", end="", flush=True)
    code = await process.wait()
    print(
        f"[{worker.number}] share {worker.share}: pytest exit code {code}", flush=True
    )
    return code == 0 and worker.coverage.exists()


async def run_part(workers: list[Worker]) -> bool:
    """Run the workers side by side; true when every one of them succeeded."""
    url = os.environ[_DATABASE_URL]
    environments = [
        {**os.environ, _DATABASE_URL: await _create_database(url, worker)}
        for worker in workers
    ]
    results = await asyncio.gather(
        *(_run(*pair) for pair in zip(workers, environments, strict=True))
    )
    return all(results)


def main(argv: list[str]) -> int:
    """Run the part named on the command line."""
    match = _SPEC.fullmatch(argv[0]) if len(argv) == 1 else None
    if match is None or not 1 <= int(match[1]) <= int(match[2]):
        print("usage: test_workers.py <part>/<parts>, e.g. 2/4", file=sys.stderr)
        return _EXIT_USAGE
    workers = plan(int(match[1]), int(match[2]), os.cpu_count() or 1)
    return 0 if asyncio.run(run_part(workers)) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
