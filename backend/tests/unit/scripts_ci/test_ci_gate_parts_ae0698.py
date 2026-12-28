"""A pull request runs every gate once, in parallel parts, and drops none of them.

Feature: the backend gate finishes in time without losing a check
  Scenario: the called workflows run every gate
  Scenario: every part blocks the merge
  Scenario: the parts of the tests together are the whole suite
  Scenario: the parts of the mutation run together are every mutant
  Scenario: a failed part turns the documented check red
  Scenario: a failed short gate turns the shared job red
  Scenario: every job installs the frontend packages the same way
  Scenario: a gate left out of a run is reported as skipped
  Scenario: an unknown gate name is refused
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
GATES = REPO_ROOT / "scripts" / "ci" / "gates.sh"
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
BASH = shutil.which("bash") or "bash"
SCOPES = ("backend", "frontend")
ADVISORY = {"mutation-advisory"}
ADVISORY_GATES = {"frontend:duplication-tests", "frontend:dead-files"}
FRONTEND_DEPS = "./.github/actions/frontend-deps"
AFTER_INSTALL = "${{ !cancelled() && steps.deps.outcome == 'success' }}"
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


def _jobs(name: str) -> dict[str, dict]:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))["jobs"]


def _quality(scope: str) -> dict[str, dict]:
    return _jobs(f"{scope}-quality-gates.yml")


# Scenario: the called workflows run every gate
@pytest.mark.parametrize("scope", SCOPES)
def test_the_called_workflow_runs_every_gate(scope: str) -> None:
    runs = [
        step.get("run", "") for job in _quality(scope).values() for step in job["steps"]
    ]
    ran = {gate for run in runs for gate in re.findall(rf"{scope}:[\w-]+", run)}

    listed = _gates(GATES, scope, "--list")

    assert listed.returncode == 0, listed.stderr
    assert ran == set(listed.stdout.split())


# Scenario: every part blocks the merge
@pytest.mark.parametrize("scope", SCOPES)
def test_every_part_blocks_the_merge(scope: str) -> None:
    jobs = _jobs("ci-gate.yml")
    call = jobs[f"{scope}-gate"]

    assert call["uses"] == f"./.github/workflows/{scope}-quality-gates.yml"
    assert "continue-on-error" not in call
    assert f"{scope}-gate" in jobs["ci-gate"]["needs"]
    assert f"needs.{scope}-gate.result" in jobs["ci-gate"]["steps"][0]["run"]
    assert "needs.detect.result" in jobs["ci-gate"]["steps"][0]["run"]
    lenient = {n for n, job in _quality(scope).items() if "continue-on-error" in job}
    assert lenient <= ADVISORY


# Scenario: the parts of the tests together are the whole suite
@pytest.mark.parametrize(
    ("scope", "job", "variable"),
    [
        ("backend", "test-part", "BACKEND_TEST_PART"),
        ("frontend", "test", "FRONTEND_TEST_PART"),
    ],
)
def test_the_test_parts_are_the_whole_suite(
    scope: str, job: str, variable: str
) -> None:
    part = _quality(scope)[job]
    numbers = part["strategy"]["matrix"]["part"]
    specs = [
        step["env"][variable]
        for step in part["steps"]
        if variable in step.get("env", {})
    ]

    assert specs == [f"${{{{ matrix.part }}}}/{len(numbers)}"]
    assert numbers == list(range(1, len(numbers) + 1))


# Scenario: the parts of the mutation run together are every mutant
def test_the_mutation_parts_are_every_mutant() -> None:
    digits = _quality("backend")["mutation-part"]["strategy"]["matrix"]["digits"]

    assert sorted("".join(digits)) == list("0123456789")


# Scenario: a failed part turns the documented check red
@pytest.mark.parametrize(
    ("job", "part"), [("test", "test-part"), ("mutation", "mutation-part")]
)
def test_a_failed_part_turns_the_documented_check_red(job: str, part: str) -> None:
    verdict = _quality("backend")[job]

    assert verdict["needs"] == [part]
    assert verdict["if"] == "${{ !cancelled() }}"
    assert verdict["steps"][0]["run"] == (
        f'test "${{{{ needs.{part}.result }}}}" = success'
    )


# Scenario: a failed short gate turns the shared job red
@pytest.mark.parametrize("scope", SCOPES)
def test_a_failed_short_gate_turns_the_shared_job_red(scope: str) -> None:
    job = _quality(scope)["checks"]
    gates = [s for s in job["steps"] if "gates.sh" in s.get("run", "")]

    names = [step["run"].removeprefix("bash scripts/ci/gates.sh ") for step in gates]
    lenient = {
        name
        for name, step in zip(names, gates, strict=True)
        if step.get("continue-on-error")
    }
    conditions = {step.get("if") for step in gates}

    assert "continue-on-error" not in job
    assert lenient == {gate for gate in ADVISORY_GATES if gate.startswith(scope)}
    assert all(re.fullmatch(rf"{scope}:[a-z0-9-]+", name) for name in names)
    assert names[0] == f"{scope}:integrity"
    assert conditions == {None, AFTER_INSTALL}
    assert "if" not in gates[0]


# Scenario: every job installs the frontend packages the same way
def test_every_job_installs_the_frontend_packages_the_same_way() -> None:
    jobs = [job for scope in SCOPES for job in _quality(scope).values()]
    steps = [step for job in jobs for step in job["steps"]]
    action = yaml.safe_load(
        (REPO_ROOT / FRONTEND_DEPS / "action.yml").read_text(encoding="utf-8")
    )
    restore = next(s for s in action["runs"]["steps"] if s.get("id") == "modules")

    assert not [step for step in steps if "npm ci" in step.get("run", "")]
    assert sum(step.get("uses") == FRONTEND_DEPS for step in steps) == len([
        *_quality("frontend"),
        "backend duplication",
    ])
    assert "frontend/package-lock.json" in restore["with"]["key"]
    assert "restore-keys" not in restore["with"]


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
