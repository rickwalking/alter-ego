"""Saved covers in the test database: the picture, its row and its generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from io import BytesIO
from uuid import uuid4

from PIL import Image

from rag_backend.application.services.carousel.cover_asset_validation import (
    CoverImageUpload,
    validate_cover_image,
)
from rag_backend.domain.constants.slide_cover import (
    COVER_KIND_AI_IMAGE,
    COVER_PURPOSE_CAROUSEL,
)
from rag_backend.domain.models.cover_generation import CoverGenerationStatus
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCreatorAssetModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.editorial.infrastructure.pov_inputs import (
    creator_asset_service,
)

START = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True, kw_only=True)
class CoverSeed:
    """A stored cover: whose it is, its colour and age, and how it was made."""

    owner_id: str
    color: int
    company: str | None = None
    generated: bool = True
    project_id: str | None = None


def _picture(color: int) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (1080, 1350), (color * 40, 20, 90)).save(buffer, format="PNG")
    return buffer.getvalue()


async def save_cover(seed: CoverSeed) -> str:
    """Store the picture through the real service; the asset id."""
    normalized = validate_cover_image(
        CoverImageUpload(
            content=_picture(seed.color),
            kind=COVER_KIND_AI_IMAGE,
            purpose=COVER_PURPOSE_CAROUSEL,
        )
    )
    async with get_session_maker()() as session:
        asset = await creator_asset_service(session).store_cover(
            seed.owner_id, normalized, seed.company
        )
        row = await session.get(CarouselCreatorAssetModel, str(asset.id))
        assert row is not None
        row.created_at = START + timedelta(days=seed.color)
        if seed.generated:
            session.add(_generation(seed, str(asset.id)))
        await session.commit()
    return str(asset.id)


def _generation(seed: CoverSeed, asset_id: str) -> CarouselCoverGenerationModel:
    return CarouselCoverGenerationModel(
        id=str(uuid4()),
        project_id=seed.project_id,
        owner_id=seed.owner_id,
        status=CoverGenerationStatus.SUCCEEDED.value,
        prompt_sha256="0" * 64,
        photo_count=1,
        photo_ids=[],
        model="m",
        cost_usd=0.0,
        result_asset_id=asset_id,
        created_at=START,
    )


async def asset_row(asset_id: str) -> CarouselCreatorAssetModel:
    """The stored row of a cover."""
    async with get_session_maker()() as session:
        row = await session.get(CarouselCreatorAssetModel, asset_id)
    assert row is not None
    return row


async def generations() -> int:
    """How many generations are recorded, which is what the limits count."""
    from sqlalchemy import func, select

    async with get_session_maker()() as session:
        count = await session.scalar(
            select(func.count()).select_from(CarouselCoverGenerationModel)
        )
    return int(count or 0)


async def new_carousel(owner_id: str, **values: object) -> str:
    """A stored Ponto de Vista carousel; its id."""
    row = CarouselProjectModel(
        id=str(uuid4()),
        topic="T",
        audience="A",
        niche="N",
        owner_id=owner_id,
        **{"content_mode": "pov", **values},
    )
    async with get_session_maker()() as session:
        session.add(row)
        await session.commit()
        return str(row.id)


async def put_on_slide_one(asset_id: str, **values: object) -> str:
    """A carousel that shows the cover; its id."""
    cover = await asset_row(asset_id)
    shown = {
        "asset_id": asset_id,
        "kind": COVER_KIND_AI_IMAGE,
        "staged_path": cover.relative_path,
    }
    return await new_carousel(str(cover.owner_id), slide_cover=shown, **values)


async def carousel(project_id: str) -> CarouselProjectModel:
    """The stored carousel."""
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, project_id)
    assert row is not None
    return row
