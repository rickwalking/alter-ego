"""Schemas of the saved covers of a company."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SavedCoverResponse(BaseModel):
    """One generated cover and how many carousels use it."""

    asset_id: UUID
    uses: int = Field(..., ge=0, description="Carousels with this cover on slide 1")
    created_at: datetime


class SavedCoverListResponse(BaseModel):
    """The covers that may be chosen, least used first."""

    items: list[SavedCoverResponse]


class SavedCoverUpdateRequest(BaseModel):
    """Hide the cover from every choice, or offer it again."""

    hidden: bool


__all__ = [
    "SavedCoverListResponse",
    "SavedCoverResponse",
    "SavedCoverUpdateRequest",
]
