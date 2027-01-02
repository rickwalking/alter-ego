"""The address Instagram fetches the slides of one post from.

A company's carousel is not public, and Instagram takes pictures only from an address
it can open without signing in. So a post gets a random key, and the key opens the
finished slides of that carousel while the post is being made, and nothing else. Only
the hash of the key is stored.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.picture_files import slide_picture
from rag_backend.domain.constants import LANGUAGE_PT
from rag_backend.modules.company_channels.constants import (
    PICTURE_ADDRESS,
    PICTURES_KEY_BYTES,
    STATE_PUBLISHING,
    STATE_WAITING,
)
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    is_approved,
    is_past,
)

_OPEN_STATES = (STATE_PUBLISHING, STATE_WAITING)
"""Between two attempts the post waits, and Instagram may still be fetching."""


def new_key() -> str:
    """256 random bits, which nobody can guess."""
    return secrets.token_urlsafe(PICTURES_KEY_BYTES)


def hash_of(key: str) -> str:
    """What is stored of a key."""
    return hashlib.sha256(key.encode()).hexdigest()


def addresses(base: str, key: str, slides: tuple[int, ...]) -> tuple[str, ...]:
    """One address for each slide, in order."""
    site = base.rstrip("/")
    return tuple(
        PICTURE_ADDRESS.format(base=site, key=key, number=number) for number in slides
    )


async def picture_for(session: AsyncSession, key: str, name: str) -> Path | None:
    """The finished slide, while its post is being made and its approval stands."""
    from rag_backend.infrastructure.database.models import (
        CarouselProjectModel,
    )
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    row = await session.scalar(select(Row).where(Row.pictures_key == hash_of(key)))
    if row is None or row.state not in _OPEN_STATES:
        return None
    if is_past(row.pictures_until, datetime.now(UTC)):
        return None
    carousel = await session.get(CarouselProjectModel, row.carousel_project_id)
    if carousel is None or not is_approved(carousel):
        return None
    return slide_picture(carousel.to_entity(), LANGUAGE_PT, name)


__all__ = ["addresses", "hash_of", "new_key", "picture_for"]
