"""The Telegram notice of a monthly cover limit: once per owner and month.

Gherkin: tests/features/autopilot_cover_limit_ae0687.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from unittest.mock import MagicMock
from urllib.parse import parse_qs

import httpx
import pytest
import pytest_asyncio
import respx
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool
from structlog.testing import capture_logs

from rag_backend.bootstrap.autopilot_worker_factory import autopilot_tick_config
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.database.config import Base
from rag_backend.modules.autopilot import bootstrap_cover
from rag_backend.modules.autopilot.application.cover_limit_notice import (
    CoverLimitNotice,
)
from rag_backend.modules.autopilot.bootstrap import runner_dependencies
from rag_backend.modules.autopilot.bootstrap_cover import cover_limit_notice
from rag_backend.modules.autopilot.domain.cover_limit import (
    CoverLimitRefusal,
    cover_limit_key,
    cover_limit_text,
)
from rag_backend.modules.autopilot.domain.exceptions import (
    TelegramDeliveryError,
    TelegramDeliveryUnknownError,
)
from rag_backend.modules.autopilot.infrastructure.cover_limit_claims import (
    SqlCoverLimitClaims,
)
from rag_backend.modules.autopilot.infrastructure.models import NotifyCursorModel
from rag_backend.modules.autopilot.recovery_constants import (
    NOTIFY_CURSOR_NAME,
    NOTIFY_CURSOR_NAME_LENGTH,
)

Sessions = async_sessionmaker[AsyncSession]

_OWNER = "33333333-3333-3333-3333-333333333333"
_DECEMBER = datetime(2026, 12, 16, 12, tzinfo=UTC)
_TOKEN = "bot-token"
_MESSAGE_URL = f"https://api.telegram.org/bot{_TOKEN}/sendMessage"
_CAP_TEXT = (
    "🖼️ Limite de 100 capas geradas neste mês atingido. Renova em 31/12 às 21:00, "
    "horário de Brasília. Até lá, os novos carrosséis usam a capa "
    "salva que você menos usou. Sem capas salvas, usam uma foto da sua "
    "biblioteca."
)


def _refusal(owner_id: str = _OWNER, moment: datetime = _DECEMBER) -> CoverLimitRefusal:
    return CoverLimitRefusal(
        owner_id=owner_id, limit=100, counts_attempts=False, moment=moment
    )


@dataclass
class _Messenger:
    errors: list[Exception] = field(default_factory=list)
    sent: list[str] = field(default_factory=list)

    async def send(self, text: str) -> None:
        if self.errors:
            raise self.errors.pop(0)
        self.sent.append(text)


@pytest_asyncio.fixture
async def sessions() -> AsyncIterator[Sessions]:
    """Real sessions over an in-memory database that only has the claim table."""
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    table = Base.metadata.tables[NotifyCursorModel.__tablename__]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=[table])
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def claims(sessions: Sessions) -> SqlCoverLimitClaims:
    return SqlCoverLimitClaims(sessions)


@pytest.mark.unit
class TestCoverLimitText:
    def test_generated_covers(self) -> None:
        """Scenario: The owner is told once when a monthly limit refuses a cover."""
        assert cover_limit_text(_refusal()) == _CAP_TEXT

    def test_attempts(self) -> None:
        """Scenario: The attempt ceiling also tells the owner."""
        text = cover_limit_text(
            CoverLimitRefusal(
                owner_id=_OWNER, limit=300, counts_attempts=True, moment=_DECEMBER
            )
        )
        assert text.startswith(
            "🖼️ Limite de 300 tentativas de gerar capa neste mês atingido "
            "(falhas contam). Renova em 31/12 às 21:00"
        )

    @pytest.mark.parametrize(
        ("moment", "renewal"),
        [
            (datetime(2026, 11, 30, 23, 59, tzinfo=UTC), "30/11 às 21:00"),
            (datetime(2027, 1, 1, 0, 0, tzinfo=UTC), "31/01 às 21:00"),
            (datetime(2027, 2, 10, tzinfo=UTC), "28/02 às 21:00"),
        ],
    )
    def test_renews_when_the_utc_month_ends(
        self, moment: datetime, renewal: str
    ) -> None:
        """Scenario: The owner is told once when a monthly limit refuses a cover."""
        assert renewal in cover_limit_text(_refusal(moment=moment))

    def test_the_key_fits_the_column_and_is_not_the_cursor(self) -> None:
        """Scenario: The next month and another owner get their own message."""
        key = cover_limit_key(_refusal())
        assert len(key) <= NOTIFY_CURSOR_NAME_LENGTH
        assert key != NOTIFY_CURSOR_NAME
        assert key.startswith("cover_cap:2026-12:")


@pytest.mark.unit
class TestCoverLimitNotice:
    async def test_second_refusal_is_silent_after_a_restart(
        self, claims: SqlCoverLimitClaims
    ) -> None:
        """Scenario: A second refusal in the same month is silent."""
        messenger = _Messenger()
        await CoverLimitNotice(claims, messenger).refused(_refusal())
        await CoverLimitNotice(claims, messenger).refused(
            _refusal(moment=datetime(2026, 12, 31, 23, 59, tzinfo=UTC))
        )
        assert messenger.sent == [_CAP_TEXT]

    async def test_next_month_and_other_owner(
        self, claims: SqlCoverLimitClaims
    ) -> None:
        """Scenario: The next month and another owner get their own message."""
        messenger = _Messenger()
        notice = CoverLimitNotice(claims, messenger)
        await notice.refused(_refusal())
        await notice.refused(_refusal(moment=datetime(2027, 1, 1, tzinfo=UTC)))
        await notice.refused(_refusal(owner_id="another-owner"))
        assert len(messenger.sent) == 3

    async def test_a_refused_message_is_tried_again(
        self, claims: SqlCoverLimitClaims
    ) -> None:
        """Scenario: A message Telegram refused is tried again at the next refusal."""
        messenger = _Messenger(errors=[TelegramDeliveryError("http_500")])
        notice = CoverLimitNotice(claims, messenger)
        with capture_logs() as logs:
            await notice.refused(_refusal())
        assert messenger.sent == []
        assert logs[-1]["outcome"] == "limit_notice_failed"
        await notice.refused(_refusal())
        await notice.refused(_refusal())
        assert messenger.sent == [_CAP_TEXT]

    async def test_a_lost_answer_is_not_sent_again(
        self, claims: SqlCoverLimitClaims
    ) -> None:
        """Scenario: A message that may have arrived is not sent again."""
        messenger = _Messenger(errors=[TelegramDeliveryUnknownError("transport")])
        notice = CoverLimitNotice(claims, messenger)
        with capture_logs() as logs:
            await notice.refused(_refusal())
        await notice.refused(_refusal())
        assert messenger.sent == []
        assert logs[-1]["outcome"] == "limit_notice_unknown"

    async def test_a_claimed_month_is_a_stored_row(
        self, sessions: Sessions, claims: SqlCoverLimitClaims
    ) -> None:
        """Scenario: A second refusal in the same month is silent."""
        await CoverLimitNotice(claims, _Messenger()).refused(_refusal())
        async with sessions() as session:
            row = await session.get(NotifyCursorModel, cover_limit_key(_refusal()))
            assert row is not None
            assert await session.get(NotifyCursorModel, NOTIFY_CURSOR_NAME) is None

    async def test_a_store_crash_is_logged(self) -> None:
        """Scenario: A crash of the notice never reaches the run."""

        class _Down:
            async def claim(self, key: str, moment: datetime) -> bool:
                raise RuntimeError("db down")

            async def release(self, key: str) -> None:
                raise AssertionError(key)

        messenger = _Messenger()
        with capture_logs() as logs:
            await CoverLimitNotice(_Down(), messenger).refused(_refusal())
        assert messenger.sent == []
        assert logs[-1]["error"] == "RuntimeError"


@pytest.mark.unit
class TestCoverLimitWiring:
    @pytest.mark.parametrize(("token", "chat_id"), [("", "42"), (_TOKEN, " ")])
    def test_no_telegram_no_notice(self, token: str, chat_id: str) -> None:
        """Scenario: A deployment without Telegram stays silent."""
        assert cover_limit_notice(token, chat_id) is None

    async def test_sends_through_telegram(
        self, sessions: Sessions, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: The owner is told once when a monthly limit refuses a cover."""
        monkeypatch.setattr(bootstrap_cover, "get_session_maker", lambda: sessions)
        notice = cover_limit_notice(_TOKEN, "42")
        assert notice is not None
        with respx.mock(assert_all_called=True) as router:
            route = router.post(_MESSAGE_URL).mock(
                return_value=httpx.Response(
                    200, json={"ok": True, "result": {"message_id": 7}}
                )
            )
            await notice.refused(_refusal())
            await notice.refused(_refusal())
        assert route.call_count == 1
        body = parse_qs(route.calls[0].request.content.decode())
        assert body["chat_id"] == ["42"]
        assert body["text"] == [_CAP_TEXT]

    async def test_a_rate_limit_never_holds_the_run(
        self, sessions: Sessions, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: A message Telegram refused is tried again at the next refusal."""
        monkeypatch.setattr(bootstrap_cover, "get_session_maker", lambda: sessions)
        notice = cover_limit_notice(_TOKEN, "42")
        assert notice is not None
        limited = httpx.Response(429, json={"parameters": {"retry_after": 50}})
        accepted = httpx.Response(200, json={"ok": True, "result": {"message_id": 7}})
        with respx.mock() as router:
            route = router.post(_MESSAGE_URL).mock(side_effect=[limited, accepted])
            await notice.refused(_refusal())
            assert route.call_count == 1
            await notice.refused(_refusal())
        assert route.call_count == 2

    @pytest.mark.parametrize(("chat_id", "wired"), [("42", True), ("", False)])
    async def test_the_worker_passes_the_notice_to_the_runner(
        self, db_session: AsyncSession, chat_id: str, wired: bool
    ) -> None:
        """Scenario: A deployment without Telegram stays silent."""
        settings = Settings(
            credentials_encryption_key="",
            telegram_bot_token=_TOKEN,
            telegram_owner_chat_id=chat_id,
        )
        config = autopilot_tick_config(settings, MagicMock())
        assert (config.cover_limit_notice is not None) is wired
        assert _TOKEN not in repr(config)
        assert runner_dependencies(db_session, config).auto_cover is not None
