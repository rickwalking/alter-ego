"""What belongs to the personal deployment and stays out of a company's.

Each business runs in its own deployment. The personal profile keeps every route and
job. For any other profile this module decides three things at startup:

* no setting of the personal channels may be present, no public address may be the
  personal site's, and the vector index needs a name of its own;
* only the listed API paths exist, so chat, blog, Scout, autopilot and a route nobody
  listed answer "not found";
* the background jobs of those features are not started.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TypeVar

from fastapi import FastAPI
from pydantic import SecretStr

from rag_backend.application.workers.workflow_workers import WorkflowWorkerServices
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import serves_personal_profile

StepT = TypeVar("StepT")

PERSONAL_ONLY_SETTINGS: tuple[str, ...] = (
    "meta_ig_access_token",
    "meta_ig_user_id",
    "meta_ads_access_token",
    "meta_ads_app_secret",
    "meta_ad_account_id",
    "meta_page_id",
    "meta_ads_ig_user_id",
    "telegram_bot_token",
    "telegram_owner_chat_id",
    "telegram_webhook_secret",
    "grokbot_api_key_sha256",
    "grokbot_image_webhook_url",
    "grokbot_image_webhook_auth_value",
    "credentials_encryption_key",
    "linkedin_client_id",
    "linkedin_client_secret",
    "autopilot_enabled",
    "autopilot_owner_user_id",
    "autopilot_persona_id",
    "autopilot_cover_consent",
    "boost_requests_enabled",
    "boost_enabled",
    "image_bridge_enabled",
    "writing_style_urls",
)
"""Channels, credentials, switches and writing samples of the personal deployment."""

PUBLIC_ADDRESS_SETTINGS: tuple[str, ...] = (
    "allowed_origins",
    "carousel_public_base_url",
    "image_bridge_public_base_url",
)

COMPANY_PATHS: tuple[str, ...] = (
    "/health",
    "/api/auth",
    "/api/admin/carousels",
    "/api/admin/users",
    "/api/business-profile",
    "/api/carousels",
    "/api/content",
    "/api/documents",
    "/api/editorial-analytics",
    "/api/generation-runs",
    "/api/knowledge",
    "/api/notifications",
    "/api/palettes",
    "/api/personas",
    "/api/projects",
    "/api/rubrics",
    "/api/studio-team",
    "/api/workflow-audit",
    "/api/workflow-board",
)
"""The API of a company deployment, each with the paths under it."""

_AUTOPILOT_BACKLOG = "/api/generation-runs/backlog/"

_PERSONAL_SITE = "marinssolutions.com"
_INDEX_SETTING = "pinecone_index_name"

ERR_NOT_ISOLATED = (
    "profile {key!r} may not run with settings of the personal deployment: {names}"
)


class DeploymentNotIsolatedError(RuntimeError):
    """A company deployment holds something of the personal one."""


def _is_set(value: object) -> bool:
    if isinstance(value, SecretStr):
        return value.get_secret_value().strip() != ""
    return value.strip() != "" if isinstance(value, str) else bool(value)


def _shares_the_index(settings: Settings) -> bool:
    default = Settings.model_fields[_INDEX_SETTING].default
    return (
        _is_set(settings.pinecone_api_key) and settings.pinecone_index_name == default
    )


def personal_settings_present(settings: Settings) -> list[str]:
    """The variables a company deployment has to remove or change, never a value."""
    names = [
        name for name in PERSONAL_ONLY_SETTINGS if _is_set(getattr(settings, name))
    ]
    names += [
        name
        for name in PUBLIC_ADDRESS_SETTINGS
        if _PERSONAL_SITE in str(getattr(settings, name)).lower()
    ]
    if _shares_the_index(settings):
        names.append(_INDEX_SETTING)
    return [name.upper() for name in names]


def validate_isolation(settings: Settings) -> None:
    """Refuse to start a company deployment that holds personal settings."""
    if serves_personal_profile(settings):
        return
    names = personal_settings_present(settings)
    if names:
        raise DeploymentNotIsolatedError(
            ERR_NOT_ISOLATED.format(
                key=settings.business_profile_key, names=", ".join(names)
            )
        )


def is_company_path(path: str) -> bool:
    """Whether a company deployment has this route."""
    if path.startswith(_AUTOPILOT_BACKLOG):
        return False
    return any(path == base or path.startswith(f"{base}/") for base in COMPANY_PATHS)


def keep_deployment_routes(app: FastAPI, settings: Settings) -> None:
    """Remove the routes a company deployment does not have."""
    if serves_personal_profile(settings):
        return
    app.router.routes[:] = [
        route
        for route in app.router.routes
        if is_company_path(str(getattr(route, "path", "")))
    ]


def personal_only(step: StepT, settings: Settings) -> StepT | None:
    """A step of the generation worker that only the personal deployment runs."""
    return step if serves_personal_profile(settings) else None


def deployment_jobs(
    services: WorkflowWorkerServices, settings: Settings
) -> WorkflowWorkerServices:
    """The background jobs of this deployment: a company runs no channel or blog job."""
    if serves_personal_profile(settings):
        return services
    return replace(
        services,
        instagram_publish=None,
        autopilot_runner=None,
        telegram_notify=None,
        credential_refresh=None,
        blog_generation_reaper=None,
        boost=None,
        repost=None,
        linkedin=None,
        publishes_blog=False,
    )


__all__ = [
    "COMPANY_PATHS",
    "PERSONAL_ONLY_SETTINGS",
    "PUBLIC_ADDRESS_SETTINGS",
    "DeploymentNotIsolatedError",
    "deployment_jobs",
    "is_company_path",
    "keep_deployment_routes",
    "personal_only",
    "personal_settings_present",
    "validate_isolation",
]
