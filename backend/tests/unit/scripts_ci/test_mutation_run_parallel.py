"""The parallel passes of the mutation run check as much as mutmut's own passes.

Feature: the mutation run uses every CPU before it tests a mutant
  Scenario: the parallel passes run every test and learn what each one reaches
  Scenario: asyncio.run after an async test does not fail a short file
  Scenario: a broken test fails both passes
  Scenario: a test file whose process dies fails both passes
  Scenario: a test that did not run or ran twice fails the pass
  Scenario: tests that cannot be collected fail the pass
  Scenario: the shares of the set-up jobs are as good as passes made here
  Scenario: a share that is missing or doubled fails both passes
  Scenario: a broken test fails its set-up share
  Scenario: a share that does not exist is refused
  Scenario: a test name with an accent is the same test each time
  Scenario: the gate runs mutmut through the parallel runner
  Scenario: the mutation parts need every set-up share

No mutant is tested here: only the two passes before that, on a small suite in a
temporary folder.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
SCRIPTS = REPO_ROOT / "scripts" / "ci"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "backend-quality-gates.yml"
DRIVER = """
import json, sys
import mutmut
import mutation_run as run
from mutmut import __main__ as main

main.ensure_config_loaded()
runner = run.ParallelRunner()
if len(sys.argv) > 1:
    runner._expected = set(json.loads(sys.argv[1]))
print(json.dumps({
    "stats": runner.run_stats(tests=[]),
    "clean": runner.run_tests(mutant_name=None, tests=set()),
    "durations": sorted(mutmut.duration_by_test),
    "reached": {k: sorted(v) for k, v in mutmut.tests_by_mangled_function_name.items()},
}))
"""
CONFIG = '[tool.mutmut]\npaths_to_mutate = ["."]\ntests_dir = ["tests"]\n'
REACHES = "import mutmut\n\ndef test_{name}():\n    mutmut._stats.add('f')\n"
BOTH_TESTS = ["tests/test_one.py::test_one", "tests/test_two.py::test_two"]
ASYNC_THEN_RUN = """
import asyncio

async def test_first():
    assert asyncio.get_running_loop()

def test_then_asyncio_run():
    asyncio.run(asyncio.sleep(0))
"""
EXIT_USAGE = 2
FAILED = {"stats": 1, "clean": 1}


def _suite(tmp_path: Path, **files: str) -> Path:
    tests = tmp_path / "mutants" / "tests"
    tests.mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text(CONFIG, encoding="utf-8")
    for name in ("one", "two"):
        text = files.get(name, REACHES.format(name=name))
        (tests / f"test_{name}.py").write_text(text, encoding="utf-8")
    return tmp_path


def _passes(folder: Path, *args: str, setup: str = "") -> tuple[dict, str]:
    result = subprocess.run(
        [sys.executable, "-c", DRIVER, *args],
        cwd=folder,
        env={"PYTHONPATH": str(SCRIPTS), "PATH": "", "MUTATION_SETUP": setup},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout.splitlines()[-1]), result.stdout


# Scenario: the parallel passes run every test and learn what each one reaches
def test_both_passes_run_every_test(tmp_path: Path) -> None:
    outcome, _ = _passes(_suite(tmp_path))

    assert outcome == {
        "stats": 0,
        "clean": 0,
        "durations": BOTH_TESTS,
        "reached": {"f": BOTH_TESTS},
    }


# Scenario: asyncio.run after an async test does not fail a short file
def test_asyncio_run_after_an_async_test_passes(tmp_path: Path) -> None:
    folder = _suite(tmp_path, two=ASYNC_THEN_RUN)
    shutil.copy(SCRIPTS.parents[1] / "backend" / "pytest.ini", folder / "mutants")

    outcome, printed = _passes(folder)

    assert outcome.items() >= {"stats": 0, "clean": 0}.items(), printed


# Scenario: a broken test fails both passes
def test_a_broken_test_fails_both_passes(tmp_path: Path) -> None:
    broken = "def test_two():\n    assert 'seeded' == 'failure'\n"

    outcome, printed = _passes(_suite(tmp_path, two=broken))

    assert outcome.items() >= FAILED.items()
    assert "FAILED: tests/test_two.py (exit code 1)" in printed
    assert "assert 'seeded' == 'failure'" in printed


# Scenario: a test file whose process dies fails both passes
@pytest.mark.parametrize("code", [0, 9])
def test_a_process_that_dies_fails_both_passes(tmp_path: Path, code: int) -> None:
    dies = f"import os\n\ndef test_two():\n    os._exit({code})\n"

    outcome, printed = _passes(_suite(tmp_path, two=dies))

    assert outcome.items() >= FAILED.items()
    assert f"FAILED: tests/test_two.py (exit code {code})" in printed


# Scenario: a test that did not run or ran twice fails the pass
@pytest.mark.parametrize(
    "expected",
    [[*BOTH_TESTS, "tests/test_two.py::test_lost"], ["tests/test_one.py::test_two"]],
)
def test_a_lost_test_fails_both_passes(tmp_path: Path, expected: list[str]) -> None:
    outcome, printed = _passes(_suite(tmp_path), json.dumps(expected))

    assert outcome.items() >= FAILED.items()
    assert "tests did not run exactly once" in printed


# Scenario: tests that cannot be collected fail the pass
def test_tests_that_cannot_be_collected_fail(tmp_path: Path) -> None:
    outcome, printed = _passes(_suite(tmp_path, two="import no_such_module\n"))

    assert outcome.items() >= FAILED.items()
    assert "pytest could not collect the tests" in printed


def _set_up(folder: Path, share: str) -> subprocess.CompletedProcess[str]:
    """What one set-up job does, on the suite in ``folder``."""
    target = folder / "shares" / f"{share[0]}.json"
    target.parent.mkdir(exist_ok=True)
    return subprocess.run(
        [
            *(sys.executable, "-P", str(SCRIPTS / "mutation_run.py")),
            *("setup", share, str(target)),
        ],
        cwd=folder,
        env={"PATH": ""},
        capture_output=True,
        text=True,
        check=False,
    )


def _project(tmp_path: Path, **files: str) -> Path:
    """A suite that the set-up copies into ``mutants`` itself."""
    shutil.move(_suite(tmp_path, **files) / "mutants" / "tests", tmp_path / "tests")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "mutated_module.py").write_text("VALUE = 1\n", encoding="utf-8")
    config = CONFIG.replace('["."]', '["src"]')
    (tmp_path / "pyproject.toml").write_text(config, encoding="utf-8")
    return tmp_path


# Scenario: the shares of the set-up jobs are as good as passes made here
def test_the_shares_are_as_good_as_passes_made_here(tmp_path: Path) -> None:
    folder = _project(tmp_path)

    shares = [_set_up(folder, share) for share in ("1/2", "2/2")]
    outcome, printed = _passes(folder, setup="shares")

    assert [share.returncode for share in shares] == [0, 0], shares
    assert outcome == {
        "stats": 0,
        "clean": 0,
        "durations": BOTH_TESTS,
        "reached": {"f": BOTH_TESTS},
    }, printed


# Scenario: a share that is missing or doubled fails both passes
@pytest.mark.parametrize("files", [[], ["1"], ["1", "2", "2"]])
def test_an_incomplete_set_up_fails(tmp_path: Path, files: list[str]) -> None:
    folder = _project(tmp_path)
    for share in ("1/2", "2/2"):
        assert _set_up(folder, share).returncode == 0
    (folder / "given").mkdir()
    for number, name in enumerate(files):
        shutil.copy(folder / "shares" / f"{name}.json", folder / f"given/{number}.json")

    outcome, printed = _passes(folder, setup="given")

    assert outcome.items() >= FAILED.items()
    assert "tests did not run exactly once" in printed


# Scenario: a broken test fails its set-up share
def test_a_broken_test_fails_its_share(tmp_path: Path) -> None:
    broken = "def test_two():\n    assert 'seeded' == 'failure'\n"
    folder = _project(tmp_path, two=broken)

    results = {share: _set_up(folder, share).returncode for share in ("1/2", "2/2")}

    assert results == {"1/2": 0, "2/2": 1}
    assert not (folder / "shares" / "2.json").exists()


# Scenario: a share that does not exist is refused
@pytest.mark.parametrize("share", ["0/4", "5/4", "4"])
def test_a_share_that_does_not_exist_is_refused(tmp_path: Path, share: str) -> None:
    assert _set_up(_project(tmp_path), share).returncode == EXIT_USAGE


# Scenario: a test name with an accent is the same test each time
def test_a_name_with_an_accent_is_one_test(tmp_path: Path) -> None:
    accent = (
        "import pytest\n\n@pytest.mark.parametrize('word', ['a'], ids=['decis\u00f5es'])"
        "\ndef test_two(word):\n    assert word\n"
    )

    outcome, printed = _passes(_suite(tmp_path, two=accent))

    assert outcome.items() >= {"stats": 0, "clean": 0}.items(), printed


# Scenario: the mutation parts need every set-up share
def test_the_mutation_parts_need_every_share() -> None:
    jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
    setup, part = jobs["mutation-setup"], jobs["mutation-part"]
    numbers = setup["strategy"]["matrix"]["part"]
    specs = [
        step["env"]["MUTATION_SETUP_PART"]
        for step in setup["steps"]
        if "MUTATION_SETUP_PART" in step.get("env", {})
    ]

    assert numbers == list(range(1, len(numbers) + 1))
    assert specs == [f"${{{{ matrix.part }}}}/{len(numbers)}"]
    assert part["needs"] == ["mutation-setup"]
    assert "if" not in part
    assert "continue-on-error" not in setup


# Scenario: the gate runs mutmut through the parallel runner
def test_the_gate_uses_the_parallel_runner(tmp_path: Path) -> None:
    bash = shutil.which("bash") or "bash"
    calls = tmp_path / "calls"
    uv = tmp_path / "uv"
    uv.write_text(f'#!{bash}\necho "$*" >> "{calls}"\nexit 1\n', encoding="utf-8")
    uv.chmod(0o755)

    result = subprocess.run(
        [bash, str(SCRIPTS / "mutation-score-gate.sh"), "75"],
        env={
            "PATH": f"{tmp_path}:/usr/bin:/bin",
            "GITHUB_ACTIONS": "true",
            "MUTATION_DIGITS": "10",
        },
        capture_output=True,
        text=True,
        check=False,
    )

    first = calls.read_text(encoding="utf-8").splitlines()[0]
    assert result.returncode != 0
    assert first == f"run python -P {SCRIPTS}/mutation_run.py run *__mutmut_*[10]"
