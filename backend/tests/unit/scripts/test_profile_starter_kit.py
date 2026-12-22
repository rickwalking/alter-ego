"""The starter kit command.

Gherkin: tests/features/profile_starter_kit.feature
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.modules.business_profile.infrastructure.starter_seed import (
    SeedOutcome,
    SeedReport,
)
from tests.support.insurance_deployment import serve_insurance

pytestmark = pytest.mark.unit

_NAME = "profile_starter_kit"
_PATH = Path(__file__).resolve().parents[3] / "scripts" / f"{_NAME}.py"


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location(_NAME, _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, _NAME, module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def session(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    opened = AsyncMock()
    opened.__aenter__.return_value = opened
    maker = MagicMock(return_value=opened)
    monkeypatch.setattr(script, "get_session_maker", lambda: maker)
    monkeypatch.setattr(script, "close_db", AsyncMock())
    return opened


async def test_review_prints_only_the_text_on_stdout(
    script: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    serve_insurance(monkeypatch)
    assert await script.main(["review"]) == 0
    printed = capsys.readouterr()
    assert printed.out.startswith("# Seguros de Vida: texto para aprovação")
    assert "sha256:" not in printed.out
    assert "approval: missing" in printed.err
    assert "review_hash: sha256:" in printed.err


async def test_seed_commits_and_reports(
    script: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    session: AsyncMock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report = SeedReport(
        SeedOutcome.CREATED, SeedOutcome.UNCHANGED, rubric_is_default=False
    )
    seed = AsyncMock(return_value=report)
    monkeypatch.setattr(script, "seed_starter_kit", seed)
    assert await script.main(["seed"]) == 0
    session.commit.assert_awaited_once()
    printed = capsys.readouterr().out
    assert "persona: created\nrubric: unchanged\n" in printed
    assert "another rubric is the default" in printed


@pytest.mark.parametrize("command", ["review", "seed"])
async def test_a_profile_without_a_kit_is_refused(
    script: ModuleType,
    session: AsyncMock,
    capsys: pytest.CaptureFixture[str],
    command: str,
) -> None:
    assert await script.main([command]) == 1
    session.commit.assert_not_awaited()
    assert "no starter kit" in capsys.readouterr().err
