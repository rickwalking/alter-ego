"""The rules of a company's channel that need no database and no Instagram.

Gherkin: tests/features/company_instagram_ae0818.feature
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.logging import redact_secrets
from rag_backend.modules.company_channels.domain.answers import meaning_of
from rag_backend.modules.company_channels.domain.errors import (
    ChannelError,
    ChannelsOffError,
)
from rag_backend.modules.company_channels.domain.renewal import TokenAge, is_due
from rag_backend.modules.company_channels.infrastructure.vault import Slot, vault_of

_NOW = datetime(2027, 1, 2, 12, tzinfo=UTC)
_TOKEN = "IGAA" + "x" * 60
_OURS = Slot("padaria", "instagram")


def _settings(key: str) -> Settings:
    return Settings(credentials_encryption_key=SecretStr(key))


def _age(
    connected: float, left: float, renewed: float | None = None, tried: float = 9
) -> TokenAge:
    """Everything in days from now."""
    return TokenAge(
        connected_at=_NOW - timedelta(days=connected),
        expires_at=_NOW + timedelta(days=left),
        renewed_at=None if renewed is None else _NOW - timedelta(days=renewed),
        tried_at=_NOW - timedelta(days=tried),
    )


# Scenario: A token is renewed in time
@pytest.mark.parametrize(
    ("age", "due"),
    [
        (_age(1.9, 58), False),
        (_age(2, 58), True),
        (_age(2, 58, tried=0.5), False),
        (_age(40, 31, renewed=29), False),
        (_age(40, 30, renewed=30), True),
        (_age(1, 10, renewed=1), True),
        (_age(1, 10.1, renewed=1), False),
        (_age(60, 0), False),
    ],
)
def test_when_a_token_is_renewed(age: TokenAge, due: bool) -> None:
    assert is_due(age, _NOW) is due


def test_a_connection_never_tried() -> None:
    fresh = TokenAge(
        connected_at=_NOW - timedelta(days=3),
        expires_at=_NOW + timedelta(days=57),
        renewed_at=None,
        tried_at=None,
    )
    assert is_due(fresh, _NOW)


# Scenario: A token that cannot be used
@pytest.mark.parametrize(
    ("graph", "ours"),
    [
        ("190", "instagram_token_expired_or_invalid"),
        ("10", "instagram_permission_missing"),
        ("200", "instagram_permission_missing"),
        ("299", "instagram_permission_missing"),
        ("300", "instagram_refused"),
        ("9", "instagram_daily_limit"),
        ("36003", "instagram_refused_the_pictures"),
        ("instagram_container_failed", "instagram_refused_the_pictures"),
        ("instagram_published_media_unknown", "perhaps_published"),
        ("instagram_credentials_not_configured", "instagram_not_connected"),
        ("something new", "instagram_refused"),
    ],
)
def test_what_an_answer_means(graph: str, ours: str) -> None:
    assert meaning_of(graph) == ours


# Scenario: A stored token moved to another company
def test_sealed_for_one_company_and_channel() -> None:
    vault = vault_of(_settings(Fernet.generate_key().decode()))
    sealed = vault.seal(_OURS, _TOKEN)
    assert _TOKEN not in sealed
    assert vault.open(_OURS, sealed) == _TOKEN
    assert vault.open(Slot("outra", "instagram"), sealed) is None
    assert vault.open(Slot("padaria", "linkedin"), sealed) is None
    assert vault.open(_OURS, "not sealed") is None


# Scenario: The token is never given back
def test_another_key_does_not_open_it() -> None:
    sealed = vault_of(_settings(Fernet.generate_key().decode())).seal(_OURS, _TOKEN)
    other = vault_of(_settings(Fernet.generate_key().decode()))
    assert other.open(_OURS, sealed) is None


@pytest.mark.parametrize("key", ["", "short"])
def test_nothing_is_stored_without_a_key(key: str) -> None:
    with pytest.raises(ChannelsOffError) as refused:
        vault_of(_settings(key))
    assert isinstance(refused.value, ChannelError)
    assert refused.value.code == "company_channels_not_available"


# Scenario: The token is never given back
@pytest.mark.parametrize("line", ["token={}", "/me?x={}&y=1", "'{}'", '{{"t":"{}"}}'])
def test_a_bare_token_in_a_log_line(line: str) -> None:
    assert _TOKEN not in redact_secrets(line.format(_TOKEN))
    assert redact_secrets("IGNORED words stay") == "IGNORED words stay"
