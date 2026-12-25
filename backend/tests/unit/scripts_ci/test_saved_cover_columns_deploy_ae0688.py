"""The deploy step of the saved-cover columns, against a stub ``docker``.

Gherkin: tests/features/saved_covers_ae0688.feature
"""

from __future__ import annotations

import os
import shutil
import subprocess  # noqa: S404  # integrity-ok: a test for a bash deploy step must invoke a subprocess (mirrors test_drain_generation_worker_ae0598.py)
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
SCRIPT = REPO_ROOT / "scripts" / "deploy" / "saved-cover-columns.sh"
DEPLOY = REPO_ROOT / ".github" / "workflows" / "deploy.yml"
BASH = shutil.which("bash") or "bash"
COMPOSE_FILE = "docker-compose.prod.yml"
MODULE_CALL = "python -m rag_backend.scripts.saved_cover_columns --apply --verify"
STACK_UP = f"docker compose -f {COMPOSE_FILE} up -d\n"
STEP = "bash scripts/deploy/saved-cover-columns.sh"
EXIT_VAR = "SAVED_COVER_COLUMNS_EXIT"
STUB = '#!/usr/bin/env bash\necho "$*" >> "$STUB_LOG"\nexit "$STUB_EXIT"\n'


def _run(
    tmp_path: Path, *args: str, docker_exit: int = 0
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """The script's result and the calls it made to ``docker``."""
    docker, log = tmp_path / "docker", tmp_path / "docker.log"
    docker.write_text(STUB, encoding="utf-8")
    docker.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ.get('PATH', '')}",
        "STUB_LOG": str(log),
        "STUB_EXIT": str(docker_exit),
    }
    done = subprocess.run(  # noqa: S603  # integrity-ok: fixed bash path, test-controlled stub and temp files
        [BASH, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
        env=env,
    )
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return done, calls


# Scenario: The deploy adds the columns once
def test_before_the_stack_a_one_off_container_runs_it(tmp_path: Path) -> None:
    done, calls = _run(tmp_path, "before", COMPOSE_FILE)
    assert done.returncode == 0
    assert calls == [
        f"compose -f {COMPOSE_FILE} run --rm --no-deps backend {MODULE_CALL}"
    ]


# Scenario: The deploy adds the columns once
def test_a_failure_before_the_stack_only_warns(tmp_path: Path) -> None:
    done, _ = _run(tmp_path, "before", COMPOSE_FILE, docker_exit=1)
    assert done.returncode == 0
    assert "::warning::" in done.stdout


# Scenario: The deploy adds the columns once
@pytest.mark.parametrize(("docker_exit", "expected"), [(0, 0), (1, 1), (137, 1)])
def test_after_the_stack_the_exit_code_is_the_result(
    tmp_path: Path, docker_exit: int, expected: int
) -> None:
    done, calls = _run(tmp_path, "after", COMPOSE_FILE, docker_exit=docker_exit)
    assert done.returncode == expected
    assert ("::error::" in done.stdout) is bool(expected)
    assert calls == [f"compose -f {COMPOSE_FILE} exec -T backend {MODULE_CALL}"]


# Scenario: The deploy adds the columns once
@pytest.mark.parametrize("args", [(), ("before",), ("now", COMPOSE_FILE)])
def test_a_wrong_call_changes_nothing(tmp_path: Path, args: tuple[str, ...]) -> None:
    done, calls = _run(tmp_path, *args)
    assert done.returncode == 2
    assert calls == []


# Scenario: The deploy adds the columns once
def test_the_deploy_runs_it_on_both_sides_of_the_stack() -> None:
    text = DEPLOY.read_text(encoding="utf-8")
    before = text.index(f"{STEP} before {COMPOSE_FILE}\n")
    stack_up = text.index(STACK_UP, before)
    after = text.index(f"{STEP} after {COMPOSE_FILE} || {EXIT_VAR}=$?\n", stack_up)
    drift = text.index("SCHEMA_DRIFT_EXIT=1", after)
    check = text.index(f'if [ "${EXIT_VAR}" -ne 0 ]', drift)
    assert "ONE_SHOT_FAILED=1" in text[check : text.index("fi\n", check)]
    assert text.index('if [ "$ONE_SHOT_FAILED" -ne 0 ]', check) > check
