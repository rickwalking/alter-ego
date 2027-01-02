"""What an answer of Instagram means for a company, as one of our own codes."""

from __future__ import annotations

from rag_backend.domain.constants.instagram_publish import (
    ERR_INSTAGRAM_CONTAINER_FAILED,
    ERR_INSTAGRAM_CREDENTIALS_NOT_CONFIGURED,
    ERR_INSTAGRAM_PUBLISHED_MEDIA_UNKNOWN,
)
from rag_backend.modules.company_channels.constants import (
    ERR_ACCESS_ENDED,
    ERR_DAILY_LIMIT,
    ERR_NOT_CONNECTED,
    ERR_PERHAPS_PUBLISHED,
    ERR_PERMISSION,
    ERR_PICTURES_REFUSED,
    ERR_REFUSED,
)

_PERMISSIONS = range(200, 300)
_CODES = {
    "3": ERR_PERMISSION,
    "9": ERR_DAILY_LIMIT,
    "10": ERR_PERMISSION,
    "190": ERR_ACCESS_ENDED,
    "9004": ERR_PICTURES_REFUSED,
    "36000": ERR_PICTURES_REFUSED,
    "36001": ERR_PICTURES_REFUSED,
    "36003": ERR_PICTURES_REFUSED,
    ERR_DAILY_LIMIT: ERR_DAILY_LIMIT,
    ERR_INSTAGRAM_CONTAINER_FAILED: ERR_PICTURES_REFUSED,
    ERR_INSTAGRAM_CREDENTIALS_NOT_CONFIGURED: ERR_NOT_CONNECTED,
    ERR_INSTAGRAM_PUBLISHED_MEDIA_UNKNOWN: ERR_PERHAPS_PUBLISHED,
}
TOKEN_PROBLEMS = frozenset({ERR_ACCESS_ENDED, ERR_PERMISSION})
"""The ones only a new token solves."""


def meaning_of(graph_code: str) -> str:
    """Our code for an error code of the Graph API or of its client."""
    if graph_code.isdigit() and int(graph_code) in _PERMISSIONS:
        return ERR_PERMISSION
    return _CODES.get(graph_code, ERR_REFUSED)


__all__ = ["TOKEN_PROBLEMS", "meaning_of"]
