"""Deploy ordering of the profile columns one-shot.

Gherkin: tests/features/business_profile_snapshot.feature
"""

from __future__ import annotations

from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[4] / ".github" / "workflows" / "deploy.yml"
STEP = "python -m rag_backend.scripts.business_profile_columns --apply --verify\n"
STACK_UP = "docker compose -f docker-compose.prod.yml up -d\n"
EXIT_VAR = "BUSINESS_PROFILE_COLUMNS_EXIT"


# Scenario: The deploy adds the profile columns without keeping the stack down
def test_the_one_shot_runs_before_stack_up_and_captures_its_failure() -> None:
    text = DEPLOY.read_text(encoding="utf-8")
    step = text.index(STEP)
    stack_up = text.index(STACK_UP, step)
    before = text[text.rindex("set +e", 0, step) : step]
    after = text[step:stack_up]

    assert "run --rm --no-deps backend" in before
    assert "set -e" not in before
    assert f"{EXIT_VAR}=$?" in after
    assert "set -e" in after
    assert "exit 1" not in after


# Scenario: The deploy adds the profile columns without keeping the stack down
def test_a_failed_one_shot_is_retried_in_the_running_backend() -> None:
    text = DEPLOY.read_text(encoding="utf-8")
    retry = text.index(STEP, text.index(STACK_UP))
    before = text[text.rindex(f'if [ "${EXIT_VAR}" -ne 0 ]', 0, retry) : retry]

    assert "set +e" in before
    assert "exec -T backend" in before
    assert f"{EXIT_VAR}=$?" in text[retry : text.index("fi\n", retry)]


# Scenario: The deploy adds the profile columns without keeping the stack down
def test_a_failure_fails_the_job_after_the_stack_is_up() -> None:
    text = DEPLOY.read_text(encoding="utf-8")
    check = text.rindex(f'if [ "${EXIT_VAR}" -ne 0 ]')
    assert check > text.index(STACK_UP)
    assert "ONE_SHOT_FAILED=1" in text[check : text.index("fi\n", check)]
    assert text.index('if [ "$ONE_SHOT_FAILED" -ne 0 ]', check) > check
