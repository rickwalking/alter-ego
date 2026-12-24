"""The monthly cover limit and its notice through the real stack, on Postgres.

Feature: Monthly cover limit and its Telegram notice
(tests/features/autopilot_cover_limit_ae0687.feature). Only the image bridge,
the background task and Telegram are stubbed. Skipped without a Postgres
``DATABASE_URL`` (CI sets one).
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.modules.autopilot.application.cover_limit_notice import (
    CoverLimitNotice,
)
from rag_backend.modules.autopilot.domain.cover_limit import CoverLimitRefusal
from rag_backend.modules.autopilot.infrastructure.cover_autostart import (
    EditorialAutoCoverScheduler,
)
from rag_backend.modules.autopilot.infrastructure.cover_limit_claims import (
    SqlCoverLimitClaims,
)
from tests.integration.pg_schema_support import isolated_schema, requires_postgres
from tests.integration.test_autopilot_cover_autostart_pg_ae0581 import (
    _fake_bridge,
    _seed,
    _spend,
    _tables,
)

_CURSOR_TABLE = "autopilot_notify_cursor"


class _Messenger:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send(self, text: str) -> None:
        await asyncio.sleep(0)
        self.sent.append(text)


@pytest.fixture
def assets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    root = tmp_path / "assets"
    root.mkdir()
    monkeypatch.setenv("CAROUSEL_CREATOR_ASSETS_DIR", str(root))
    get_settings.cache_clear()
    yield root
    get_settings.cache_clear()


def _notice(engine: AsyncEngine, messenger: _Messenger) -> CoverLimitNotice:
    factory = async_sessionmaker(engine, expire_on_commit=False)
    return CoverLimitNotice(SqlCoverLimitClaims(factory), messenger)


async def _start_after(
    engine: AsyncEngine, assets: Path, spent: tuple[int, str]
) -> _Messenger:
    """Two automatic starts, each on a new scheduler, after ``spent`` rows."""
    owner_id, project_id, _ = await _seed(engine, assets)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        await _spend(session, owner_id, *spent)
    messenger = _Messenger()
    for _ in range(2):
        scheduler = EditorialAutoCoverScheduler(
            factory, consent=True, limit_notice=_notice(engine, messenger)
        )
        await scheduler.start_cover(project_id)
    return messenger


@requires_postgres
async def test_the_forty_first_cover_starts_and_tells_nobody(
    assets: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: The forty-first cover of the month is accepted.

    The second start skips as ``already_exists``, which sends nothing either
    (Scenario: Another skip reason sends nothing).
    """
    scheduled = _fake_bridge(monkeypatch)
    async with isolated_schema([*_tables(), _CURSOR_TABLE]) as engine:
        messenger = await _start_after(engine, assets, (40, "succeeded"))
    assert len(scheduled) == 1
    assert messenger.sent == []


@requires_postgres
@pytest.mark.parametrize(
    ("spent", "limit"),
    [((100, "succeeded"), "100 capas"), ((300, "failed"), "300 tentativas")],
)
async def test_a_monthly_limit_tells_the_owner_once(
    assets: Path,
    monkeypatch: pytest.MonkeyPatch,
    spent: tuple[int, str],
    limit: str,
) -> None:
    """Scenario: The owner is told once when a monthly limit refuses a cover."""
    scheduled = _fake_bridge(monkeypatch)
    async with isolated_schema([*_tables(), _CURSOR_TABLE]) as engine:
        messenger = await _start_after(engine, assets, spent)
    assert scheduled == []
    assert len(messenger.sent) == 1
    assert limit in messenger.sent[0]


@requires_postgres
async def test_two_processes_send_one_message() -> None:
    """Scenario: Two processes refused at the same time send one message."""
    refusal = CoverLimitRefusal(
        owner_id="owner", limit=100, counts_attempts=False, moment=datetime.now(UTC)
    )
    messenger = _Messenger()
    async with isolated_schema([_CURSOR_TABLE]) as engine:
        await asyncio.gather(
            *(_notice(engine, messenger).refused(refusal) for _ in range(5))
        )
    assert len(messenger.sent) == 1
