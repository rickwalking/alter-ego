"""Settings of a deployment with LinkedIn."""

from __future__ import annotations

import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr

from rag_backend.infrastructure.config.settings import Settings, get_settings


@pytest.fixture
def linkedin_settings() -> Settings:
    return get_settings().model_copy(
        update={
            "linkedin_client_id": "id",
            "linkedin_client_secret": SecretStr("app-secret"),
            "credentials_encryption_key": SecretStr(Fernet.generate_key().decode()),
            "carousel_public_base_url": "https://studio.test/",
        }
    )
