"""Store how a persona signs its carousels."""

from __future__ import annotations

import asyncio

from fastapi import HTTPException, status

from rag_backend.api.schemas.persona_identity import PublicIdentityBody
from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetValidationError,
)
from rag_backend.application.services.persona_photo import persona_photo
from rag_backend.domain.models.author_identity import AuthorIdentity, author_identity


async def stored_identity(
    body: PublicIdentityBody | None, stored: object
) -> dict[str, object] | None:
    """What to keep of ``body``; None when it says nothing.

    A photo that is already kept is not made again. Answers 422 with a code when the
    sent one cannot be used.
    """
    if body is None:
        return None
    known = author_identity(stored)
    photo = body.photo
    if photo is not None and (known is None or photo != known.photo):
        try:
            photo = await asyncio.to_thread(persona_photo, photo)
        except CreatorAssetValidationError as exc:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, detail=exc.code
            ) from exc
    signs = AuthorIdentity(**{**body.model_dump(), "photo": photo})
    return None if signs.is_empty else signs.model_dump(exclude={"owns_studio"})


__all__ = ["stored_identity"]
