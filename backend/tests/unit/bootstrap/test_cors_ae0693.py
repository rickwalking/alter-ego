"""Which site may read an answer with the visitor's cookies.

Gherkin: tests/features/security_hardening_ae0693.feature
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from httpx import ASGITransport, AsyncClient

from rag_backend.api.app import create_app
from rag_backend.infrastructure.config.settings import get_settings

_OWN_SITE = "https://studio.example.com"
_OTHER_SITE = "https://elsewhere.example.com"
_CREDENTIALS = "access-control-allow-credentials"
_ORIGIN = "access-control-allow-origin"


@pytest.fixture
def _fresh_settings() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


async def _headers_for(site: str) -> dict[str, str]:
    """What ``/health`` tells a browser on ``site`` that sends cookies."""
    asked = {"Origin": site, "Cookie": "access_token=x"}
    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        return dict((await client.get("/health", headers=asked)).headers)


# Scenario: No origin is configured
@pytest.mark.unit
@pytest.mark.parametrize("configured", ["*", ""])
@pytest.mark.usefixtures("_fresh_settings")
async def test_no_site_reads_with_cookies_when_any_is_allowed(
    monkeypatch: pytest.MonkeyPatch, configured: str
) -> None:
    monkeypatch.setenv("ALLOWED_ORIGINS", configured)
    get_settings.cache_clear()
    assert _CREDENTIALS not in await _headers_for(_OTHER_SITE)


# Scenario: An origin is configured
@pytest.mark.unit
@pytest.mark.usefixtures("_fresh_settings")
async def test_only_the_configured_site_reads_with_cookies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ALLOWED_ORIGINS", _OWN_SITE)
    get_settings.cache_clear()
    own = await _headers_for(_OWN_SITE)
    assert (own[_ORIGIN], own[_CREDENTIALS]) == (_OWN_SITE, "true")
    assert _ORIGIN not in await _headers_for(_OTHER_SITE)
