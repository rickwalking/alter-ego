"""A company deployment holds nothing of the personal one.

Gherkin: tests/features/isolated_deployment_ae0664.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import fields, replace
from types import ModuleType
from unittest.mock import AsyncMock, MagicMock

import jwt
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Cookies

from rag_backend.application.workers import workflow_workers
from rag_backend.application.workers.workflow_workers import (
    WorkflowWorkerServices,
    run_workflow_workers,
)
from rag_backend.bootstrap import app_factory
from rag_backend.bootstrap.app_factory import create_app
from rag_backend.bootstrap.deployment_isolation import (
    PERSONAL_ONLY_SETTINGS,
    deployment_jobs,
    is_company_path,
    personal_only,
)
from rag_backend.bootstrap.startup_validation import (
    StartupValidationError,
    validate_deployed_profile,
)
from rag_backend.infrastructure.config.settings import Settings, get_settings
from rag_backend.worker import main as worker_main
from rag_backend.worker.periodic import PeriodicSteps, run_periodic_once
from tests.support.insurance_deployment import INSURANCE_KEY

pytestmark = pytest.mark.unit

_SECRET = "a-value-that-must-not-be-shown"
_PERSONAL_JOBS = (
    "instagram_publish",
    "autopilot_runner",
    "telegram_notify",
    "credential_refresh",
    "blog_generation_reaper",
    "boost",
    "repost",
)
_PERSONAL_PATHS = (
    "/api/admin/companies",
    "/api/invitations",
    "/api/admin/migration",
    "/api/autopilot",
    "/api/blog-images",
    "/api/blog-posts",
    "/api/content-calendar",
    "/api/conversations",
    "/api/generation-runs/backlog/",
    "/api/instagram",
    "/api/public",
    "/api/search",
    "/api/telegram",
    "/api/v1/image-bridge",
    "/openapi.json",
    "/r/",
)
_PERSONAL_PREFIXES = ("meta_", "telegram_", "grokbot_")
_NOT_CHANNELS = {
    "meta_ig_graph_base",
    "meta_ads_graph_base",
    "grokbot_image_webhook_auth_header",
    "telegram_alerts_bot_token",
    "telegram_alerts_chat_id",
}


def _settings(key: str = INSURANCE_KEY, **changes: object) -> Settings:
    clean = {
        name: False if Settings.model_fields[name].annotation is bool else ""
        for name in PERSONAL_ONLY_SETTINGS
    }
    values: dict[str, object] = {
        **clean,
        "business_profile_key": key,
        "business_profile_allow_draft": True,
        "allowed_origins": "https://seguros.example.com",
        "carousel_public_base_url": "https://seguros.example.com",
        "image_bridge_public_base_url": "",
        "pinecone_api_key": "key",
        "pinecone_index_name": "seguros-index",
    }
    return Settings.model_validate({**values, **changes})


@pytest.fixture
def company_app(monkeypatch: pytest.MonkeyPatch) -> Iterator[FastAPI]:
    monkeypatch.setenv("BUSINESS_PROFILE_KEY", INSURANCE_KEY)
    monkeypatch.setenv("BUSINESS_PROFILE_ALLOW_DRAFT", "true")
    monkeypatch.setenv("SECRET_KEY", "the-signing-key-of-this-deployment")
    get_settings.cache_clear()
    yield create_app()
    get_settings.cache_clear()


def _client(app: FastAPI, cookies: Cookies | None = None) -> AsyncClient:
    return AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test", cookies=cookies
    )


def _paths(app: FastAPI) -> set[str]:
    return {str(getattr(route, "path", "")) for route in app.routes}


# Scenario: Personal credential copied by mistake
@pytest.mark.parametrize("name", PERSONAL_ONLY_SETTINGS)
def test_a_personal_setting_stops_startup(name: str) -> None:
    is_switch = Settings.model_fields[name].annotation is bool
    settings = _settings(**{name: True if is_switch else _SECRET})
    with pytest.raises(StartupValidationError, match=rf"\b{name.upper()}$") as caught:
        validate_deployed_profile(settings)
    assert _SECRET not in str(caught.value)


def test_every_channel_setting_is_on_the_list() -> None:
    channels = {
        name for name in Settings.model_fields if name.startswith(_PERSONAL_PREFIXES)
    }
    assert channels - _NOT_CHANNELS <= set(PERSONAL_ONLY_SETTINGS)


# Scenario: Personal address or search index copied by mistake
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("allowed_origins", "https://a.example.com,https://MarinsSolutions.com"),
        ("carousel_public_base_url", "https://marinssolutions.com"),
        ("image_bridge_public_base_url", "https://marinssolutions.com"),
        ("pinecone_index_name", "rag-index"),
    ],
)
def test_a_shared_address_or_index_stops_startup(name: str, value: str) -> None:
    with pytest.raises(StartupValidationError, match=rf"\b{name.upper()}$"):
        validate_deployed_profile(_settings(**{name: value}))


# Scenario: A clean insurance deployment
def test_a_clean_company_deployment_starts() -> None:
    validate_deployed_profile(_settings())
    validate_deployed_profile(
        _settings(pinecone_api_key="", pinecone_index_name="rag-index")
    )


# Scenario: Personal deployment is unchanged
@pytest.mark.parametrize("key", ["", "pedro"])
def test_the_personal_deployment_keeps_its_settings(key: str) -> None:
    validate_deployed_profile(
        _settings(
            key,
            meta_ig_user_id="1",
            autopilot_enabled=True,
            allowed_origins="https://marinssolutions.com",
            pinecone_index_name="rag-index",
        )
    )


# Scenario: Personal features are off
@pytest.mark.parametrize(
    "path",
    [
        "/api/conversations",
        "/api/search",
        "/api/blog-posts",
        "/api/public/blog-posts",
        "/api/autopilot/topics",
        "/api/autopilot/signals",
        "/api/telegram/webhook",
        "/api/content-calendar",
        "/api/instagram/insights",
        "/r/some-id/preview.mp4",
        "/api/generation-runs/backlog/some-id/generate",
    ],
)
async def test_a_personal_feature_is_not_found(company_app: FastAPI, path: str) -> None:
    async with _client(company_app) as client:
        assert (await client.get(path)).status_code == 404
        assert (await client.post(path, json={})).status_code == 404


# Scenario: Personal features are off
async def test_the_studio_api_is_still_there(company_app: FastAPI) -> None:
    async with _client(company_app) as client:
        assert (await client.get("/health")).status_code == 200
        for path in ("/api/auth/me", "/api/business-profile"):
            assert (await client.get(path)).status_code == 401, path


# Scenario: Every route has a decision
def test_every_route_is_either_the_companys_or_personal() -> None:
    undecided = {
        path
        for path in _paths(create_app())
        if is_company_path(path) == path.startswith(_PERSONAL_PATHS)
    }
    assert undecided <= {"/docs", "/docs/oauth2-redirect", "/redoc"}


# Scenario: Every route has a decision
def test_a_route_nobody_listed_does_not_exist_on_a_company() -> None:
    assert not is_company_path("/api/new-feature")
    assert not is_company_path("/api/carouselsx")
    assert not is_company_path("")


# Scenario: Personal deployment is unchanged
def test_the_company_app_only_loses_routes(company_app: FastAPI) -> None:
    get_settings.cache_clear()
    with pytest.MonkeyPatch.context() as patch:
        patch.delenv("BUSINESS_PROFILE_KEY")
        personal = _paths(create_app())
    assert _paths(company_app) == {path for path in personal if is_company_path(path)}
    assert "/api/conversations" in personal


def _all_jobs() -> WorkflowWorkerServices:
    names = {item.name for item in fields(WorkflowWorkerServices)} - {"publishes_blog"}
    return WorkflowWorkerServices(**{name: MagicMock() for name in names})


# Scenario: Personal jobs do not run
def test_a_company_runs_no_personal_job() -> None:
    jobs = deployment_jobs(_all_jobs(), _settings())
    assert [name for name in _PERSONAL_JOBS if getattr(jobs, name) is not None] == []
    assert jobs.publishes_blog is False
    assert jobs.carousel_auto_archiver is not None


# Scenario: Personal deployment is unchanged
def test_the_personal_deployment_keeps_its_jobs() -> None:
    jobs = _all_jobs()
    assert deployment_jobs(jobs, _settings("pedro")) is jobs
    assert jobs.publishes_blog is True


# Scenario: Personal jobs do not run
@pytest.mark.parametrize("publishes", [True, False])
async def test_the_worker_publishes_scheduled_posts_only_with_a_blog(
    monkeypatch: pytest.MonkeyPatch, publishes: bool
) -> None:
    stop = asyncio.Event()
    scheduler = MagicMock(process_due_posts=AsyncMock(return_value=0))

    async def one_tick(*_args: object) -> dict[str, int]:
        stop.set()
        return {}

    monkeypatch.setattr(
        workflow_workers, "ScheduledPublishService", lambda *_args: scheduler
    )
    monkeypatch.setattr(workflow_workers, "_run_tick", one_tick)
    session = MagicMock()
    session.return_value.__aenter__.return_value = AsyncMock()
    monkeypatch.setattr(workflow_workers, "get_session_maker", lambda: session)
    services = WorkflowWorkerServices(
        auto_rejector_factory=MagicMock(), publishes_blog=publishes
    )
    await run_workflow_workers(_settings(redis_url=""), stop, services)
    assert scheduler.process_due_posts.await_count == int(publishes)


# Scenario: Personal jobs do not run
async def test_the_generation_worker_of_a_company_has_no_autopilot_sweep() -> None:
    bridge = MagicMock(sweep=AsyncMock(return_value=0))
    steps = PeriodicSteps(
        sessions=MagicMock(side_effect=RuntimeError),
        reaper=MagicMock(),
        drift=None,
        republish=MagicMock(),
        bridge=personal_only(bridge, _settings()),
    )
    await run_periodic_once(steps)
    bridge.sweep.assert_not_awaited()
    kept = replace(steps, bridge=personal_only(bridge, _settings("pedro")))
    await run_periodic_once(kept)
    bridge.sweep.assert_awaited_once()


# Scenario: A refused deployment sends nothing out
@pytest.mark.parametrize("module", [app_factory, worker_main])
async def test_tracing_does_not_start_before_the_check(
    monkeypatch: pytest.MonkeyPatch, module: ModuleType
) -> None:
    refused = _settings(telegram_bot_token=_SECRET)
    tracing = MagicMock()
    monkeypatch.setattr(module, "get_settings", lambda: refused)
    monkeypatch.setattr(module, "init_observability", tracing)
    starts = {
        app_factory: lambda: app_factory.lifespan(FastAPI()),
        worker_main: worker_main.create_pgqueuer,
    }
    with pytest.raises(StartupValidationError):
        async with starts[module]():
            pass
    tracing.assert_not_called()


# Scenario: Foreign session
async def test_a_session_of_another_deployment_is_refused(
    company_app: FastAPI,
) -> None:
    token = jwt.encode(
        {"sub": "u", "role": "admin", "exp": 4102444800},
        "the-signing-key-of-another-deployment",
        "HS256",
    )
    async with _client(company_app, Cookies({"access_token": token})) as client:
        assert (await client.get("/api/business-profile")).status_code == 401
