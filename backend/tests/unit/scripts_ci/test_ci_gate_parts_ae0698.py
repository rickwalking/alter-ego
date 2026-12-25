"""The CI gate runs the backend gates in parallel parts and drops none of them.

Feature: the backend gate finishes in time without losing a check
  Scenario: the parts together run every backend gate exactly once
  Scenario: every part blocks the merge
  Scenario: a gate left out of a run is reported as skipped
  Scenario: an unknown gate name is refused
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
GATES = REPO_ROOT / "scripts" / "ci" / "gates.sh"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci-gate.yml"
BASH = shutil.which("bash") or "bash"
BACKEND_JOB = "backend-gate"
EXIT_USAGE = 2


def _gates(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [BASH, str(script), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env={**os.environ, "GATES_REQUIRE_ALL": "0"},
        check=False,
    )


def _listed(*args: str) -> list[str]:
    result = _gates(GATES, *args, "--list")
    assert result.returncode == 0, result.stderr
    return result.stdout.split()


def _part_gates(gates: str) -> list[str]:
    target = gates.split()[0]
    return [target] if ":" in target else _listed(*gates.split())


# Scenario: the parts together run every backend gate exactly once
def test_the_parts_cover_every_backend_gate_once() -> None:
    job = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"][BACKEND_JOB]
    parts = job["strategy"]["matrix"]["include"]

    ran = [gate for part in parts for gate in _part_gates(part["gates"])]

    assert sorted(ran) == sorted(_listed("backend"))
    assert "backend:mutation" in ran
    assert any("${{ matrix.gates }}" in step.get("run", "") for step in job["steps"])


# Scenario: every part blocks the merge
def test_every_part_blocks_the_merge() -> None:
    jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
    job = jobs[BACKEND_JOB]

    assert BACKEND_JOB in jobs["ci-gate"]["needs"]
    assert "needs.backend-gate.result" in jobs["ci-gate"]["steps"][0]["run"]
    assert "continue-on-error" not in job
    assert all("continue-on-error" not in step for step in job["steps"])


# Scenario: a gate left out of a run is reported as skipped
def test_a_gate_left_out_is_reported_as_skipped(tmp_path: Path) -> None:
    script = tmp_path / "scripts" / "ci" / "gates.sh"
    shutil.copytree(REPO_ROOT / "scripts" / "lib", tmp_path / "scripts" / "lib")
    script.parent.mkdir()
    source = GATES.read_text(encoding="utf-8")
    script.write_text(source.replace('( "$fn" )', "( true )"), encoding="utf-8")

    result = _gates(script, "backend", "--except=mutation")

    assert result.returncode == 0, result.stdout + result.stderr
    assert '{"gate":"backend:mutation","status":"SKIP"}' in result.stdout
    assert '{"gate":"backend:test","status":"PASS"}' in result.stdout


# Scenario: an unknown gate name is refused
@pytest.mark.parametrize(
    "args", [("backend", "--except=mutations"), ("all", "--except=mutation")]
)
def test_a_wrong_exception_is_refused(args: tuple[str, ...]) -> None:
    assert _gates(GATES, *args).returncode == EXIT_USAGE
