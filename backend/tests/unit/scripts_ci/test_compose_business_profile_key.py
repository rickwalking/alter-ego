"""Production compose hands the deployment's profile key to both app services.

Gherkin: tests/features/business_profile_registry.feature
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

COMPOSE = Path(__file__).resolve().parents[4] / "docker-compose.prod.yml"


# Scenario: Production compose passes the profile key on
@pytest.mark.parametrize("service", ["backend", "generation-worker"])
def test_the_service_receives_the_profile_key(service: str) -> None:
    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    environment = services[service]["environment"]
    assert environment["BUSINESS_PROFILE_KEY"] == "${BUSINESS_PROFILE_KEY:-}"


# Scenario: Production compose passes the profile key on
@pytest.mark.parametrize("service", ["backend", "generation-worker"])
def test_the_service_receives_the_search_index_name(service: str) -> None:
    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    environment = services[service]["environment"]
    assert environment["PINECONE_INDEX_NAME"] == "${PINECONE_INDEX_NAME:-rag-index}"


@pytest.mark.parametrize("service", ["backend", "generation-worker", "frontend"])
def test_the_service_receives_the_companies_it_serves(service: str) -> None:
    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    environment = services[service]["environment"]
    assert environment["BUSINESS_PROFILE_TENANTS"] == "${BUSINESS_PROFILE_TENANTS:-}"
