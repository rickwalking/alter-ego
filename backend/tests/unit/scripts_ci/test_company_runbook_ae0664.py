"""The company runbook gives a server that starts.

Gherkin: tests/features/isolated_deployment_ae0664.feature
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from rag_backend.bootstrap.deployment_isolation import (
    personal_settings_present,
    validate_isolation,
)
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import serves_personal_profile

pytestmark = pytest.mark.unit

_ROOT = Path(__file__).resolve().parents[4]
_DOCKERFILE = _ROOT / "backend/Dockerfile"
_COMPOSE = _ROOT / "docker-compose.prod.yml"
_RUNBOOK = (_ROOT / "docs/deployment/COMPANY_DEPLOYMENT.md").read_text(encoding="utf-8")
_REFERENCE = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")
_LINE = re.compile(r"^ +([A-Z][A-Z0-9_]+)=(.*)$", re.MULTILINE)
_QUEUE_STEP = "rag_backend.scripts.generation_queue_schema --apply --verify"


def _runbook_env() -> dict[str, str]:
    return dict(_LINE.findall(_RUNBOOK))


def _service_settings(service: str, env: dict[str, str]) -> Settings:
    services = yaml.safe_load(_COMPOSE.read_text(encoding="utf-8"))["services"]
    filled = {
        name.lower(): _REFERENCE.sub(
            lambda found: env.get(found[1]) or found[2] or "", str(value)
        )
        for name, value in services[service]["environment"].items()
    }
    known = {name: filled[name] for name in filled if name in Settings.model_fields}
    return Settings.model_validate(known)


# Scenario: The runbook's settings start
@pytest.mark.parametrize("service", ["backend", "generation-worker"])
def test_the_runbook_settings_pass_the_isolation_check(service: str) -> None:
    settings = _service_settings(service, _runbook_env())
    assert not serves_personal_profile(settings)
    validate_isolation(settings)


# Scenario: The runbook's settings start
@pytest.mark.parametrize("name", ["CAROUSEL_PUBLIC_BASE_URL", "PINECONE_INDEX_NAME"])
def test_a_setting_the_runbook_forgets_is_caught(name: str) -> None:
    env = {key: value for key, value in _runbook_env().items() if key != name}
    assert personal_settings_present(_service_settings("backend", env)) == [name]


# Scenario: The runbook's settings start
def test_the_queue_tables_come_after_the_application_tables() -> None:
    create = _RUNBOOK.split("## Create")[1].split("## Back up")[0]
    backend = create.index("up -d --build --wait backend")
    assert backend < create.index(_QUEUE_STEP) < create.rindex("up -d")


# Scenario: A new server can store images
@pytest.mark.parametrize("service", ["backend", "generation-worker"])
def test_the_image_owns_the_folder_its_volume_covers(service: str) -> None:
    services = yaml.safe_load(_COMPOSE.read_text(encoding="utf-8"))["services"]
    folder = services[service]["volumes"][0].split(":")[1]
    as_root = _DOCKERFILE.read_text(encoding="utf-8").split("\nUSER fastapi")[0]
    assert f"RUN install -d -o fastapi -g fastapi {folder}\n" in as_root
