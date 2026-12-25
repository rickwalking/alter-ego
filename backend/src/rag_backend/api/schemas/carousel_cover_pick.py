"""Schemas for the publish-step slide-1 cover picker."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class CoverOptionResponse(BaseModel):
    """One image slide 1 may show: a photo, a generated or saved cover, the offer."""

    asset_id: UUID
    source: str = Field(..., description="library | generated | offer | saved")
    kind: str = Field("", description="GrokBot cover kind (ai_image | screenshot)")


class CoverOptionsResponse(BaseModel):
    """The current slide-1 image and the options, library photos first."""

    project_id: str
    current_asset_id: UUID | None
    options: list[CoverOptionResponse]


class CoverPickRequest(BaseModel):
    """The chosen asset and the workflow lock version the page read."""

    asset_id: UUID
    expected_version: int = Field(..., ge=1)


class CoverPickResponse(BaseModel):
    """The switch was stored and the slides + PDFs re-rendered;
    ``review_reopened`` when it dropped the carousel's approval (the owner
    approves the new render again)."""

    project_id: str
    status: str
    current_asset_id: UUID | None
    artifact_version: str | None = None
    review_reopened: bool = False


__all__ = [
    "CoverOptionResponse",
    "CoverOptionsResponse",
    "CoverPickRequest",
    "CoverPickResponse",
]
