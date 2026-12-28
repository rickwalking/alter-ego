"""No test process starts with an event loop that nobody closes.

Feature: a test file passes alone as well as in the whole suite
  Scenario: async tests followed by asyncio.run leave no open event loop
"""

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
SUITE = """
import asyncio


async def test_first():
    assert asyncio.get_running_loop()


def test_then_asyncio_run():
    asyncio.run(asyncio.sleep(0))
"""


# Scenario: async tests followed by asyncio.run leave no open event loop
def test_asyncio_run_after_an_async_test_leaves_no_loop(tmp_path: Path) -> None:
    suite = tmp_path / "test_suite.py"
    suite.write_text(SUITE, encoding="utf-8")

    result = subprocess.run(
        [
            *(sys.executable, "-m", "pytest", "-q", "-p", "tests.conftest"),
            *("-c", str(BACKEND / "pytest.ini"), f"--rootdir={tmp_path}", str(suite)),
        ],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "2 passed" in result.stdout
