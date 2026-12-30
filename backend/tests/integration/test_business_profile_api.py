"""``GET /api/business-profile`` through the real app.

Gherkin: tests/features/business_profile_registry.feature
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import Settings, get_settings
from tests.integration.conftest import auth_headers_for, create_test_user

_URL = "/api/business-profile"
_PEDRO = {
    "key": "pedro",
    "display_name": "Pedro Marins",
    "status": "active",
    "modes": [
        "news_analysis",
        "pov",
        "pov_news",
        "educational",
        "story",
        "curiosities",
    ],
    "default_mode": "news_analysis",
    "voice_mode": "personal",
    "persona_name": "Pedro",
    "audience": None,
    "source_domains": [],
    "citation_required": False,
    "compliance": "none",
    "blocks_slop": False,
    "template": "neon_shell",
    "fonts": [],
    "publication_enabled": True,
}
_INSURANCE = {
    "key": "seguros-de-vida",
    "display_name": "Seguros de Vida",
    "status": "beta",
    "modes": ["educational", "news_analysis", "curiosities"],
    "default_mode": "educational",
    "voice_mode": "institutional",
    "persona_name": "Seguros de Vida",
    "audience": (
        "Adultos que já têm ou estão pensando em um seguro de vida, "
        "inclusive o da empresa"
    ),
    "source_domains": ["planalto.gov.br", "gov.br", "susep.gov.br"],
    "citation_required": True,
    "compliance": "life_insurance/v1",
    "blocks_slop": True,
    "template": "etiqueta",
    "fonts": ["Gabarito", "Gochi Hand"],
    "publication_enabled": False,
}


@pytest_asyncio.fixture
async def profile_app(tmp_path: Path) -> AsyncGenerator[FastAPI, None]:
    """The app over an empty file-backed SQLite database."""
    from sqlalchemy.ext.asyncio import create_async_engine

    import rag_backend.infrastructure.database.config as db_config
    from rag_backend.api.app import create_app
    from rag_backend.infrastructure.database.config import Base, close_db

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'profile.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    db_config.c_engine = engine
    try:
        yield create_app()
    finally:
        db_config.c_engine = None
        await close_db()
        await engine.dispose()


async def _get(app: FastAPI, url: str, role: UserRole = UserRole.EDITOR) -> object:
    user = await create_test_user("profile@integration.example.com", role)
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers_for(user)
    ) as client:
        response = await client.get(url)
    assert response.status_code == 200
    return response.json()


@pytest.mark.integration
class TestBusinessProfileApi:
    # Scenario: The deployment serves one profile
    async def test_insurance_deployment_returns_only_its_profile(
        self, profile_app: FastAPI, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("BUSINESS_PROFILE_KEY", "seguros-de-vida")
        get_settings.cache_clear()
        try:
            assert await _get(profile_app, _URL) == _INSURANCE
        finally:
            monkeypatch.undo()
            get_settings.cache_clear()

    async def test_unset_deployment_returns_pedro(self, profile_app: FastAPI) -> None:
        profile_app.dependency_overrides[get_settings] = lambda: Settings()
        assert await _get(profile_app, _URL, UserRole.ADMIN) == _PEDRO

    # Scenario: A request cannot choose the profile
    async def test_a_key_in_the_request_is_ignored(self, profile_app: FastAPI) -> None:
        profile_app.dependency_overrides[get_settings] = lambda: Settings()
        url = f"{_URL}?key=seguros-de-vida&business_profile_key=seguros-de-vida"
        assert await _get(profile_app, url) == _PEDRO

    # Scenario: An anonymous visitor cannot read the profile
    async def test_anonymous_request_is_refused(self, profile_app: FastAPI) -> None:
        transport = ASGITransport(app=profile_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(_URL)
        assert response.status_code == 401
