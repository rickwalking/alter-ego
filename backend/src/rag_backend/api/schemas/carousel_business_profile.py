"""The business profile is the server's choice, never the client's (ADR-0032)."""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, model_validator

SERVER_OWNED_PROFILE_FIELDS = ("business_profile_key", "business_profile_snapshot")
ERR_PROFILE_SERVER_OWNED = "{} is set by the server and cannot be sent"


class ServerOwnedProfile(BaseModel):
    """Refuses a request body that names a business profile (422)."""

    @model_validator(mode="before")
    @classmethod
    def _refuse_profile_fields(cls, data: object) -> object:
        if isinstance(data, Mapping):
            for name in SERVER_OWNED_PROFILE_FIELDS:
                if name in data:
                    raise ValueError(ERR_PROFILE_SERVER_OWNED.format(name))
        return data


__all__ = ["ServerOwnedProfile"]
