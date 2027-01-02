"""The HTTP client every call to Instagram is made with."""

from __future__ import annotations

import httpx

_TIMEOUT_SECONDS = 30.0


def instagram_client() -> httpx.AsyncClient:
    """A connection that takes nothing from the environment."""
    return httpx.AsyncClient(timeout=_TIMEOUT_SECONDS, trust_env=False)


__all__ = ["instagram_client"]
