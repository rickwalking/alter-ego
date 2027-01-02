"""When a token is renewed."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from rag_backend.modules.company_channels.constants import (
    FIRST_RENEWAL_AFTER,
    RENEWAL_BEFORE_END,
    RENEWAL_EVERY,
    RENEWAL_RETRY,
)


@dataclass(frozen=True, kw_only=True)
class TokenAge:
    """The times of one stored token, all with a time zone."""

    connected_at: datetime
    expires_at: datetime
    renewed_at: datetime | None
    tried_at: datetime | None


def is_due(age: TokenAge, now: datetime) -> bool:
    """Early and then every month, always well before the end, once a day at most.

    A token Instagram made earlier than today ends sooner than it seems, and only a
    renewal says when, so the first one does not wait.
    """
    if age.expires_at <= now:
        return False
    if age.tried_at is not None and now - age.tried_at < RENEWAL_RETRY:
        return False
    if age.expires_at - now <= RENEWAL_BEFORE_END:
        return True
    if age.renewed_at is None:
        return now - age.connected_at >= FIRST_RENEWAL_AFTER
    return now - age.renewed_at >= RENEWAL_EVERY


__all__ = ["TokenAge", "is_due"]
