"""How a persona signs its carousels, as the persona page sends and reads it."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from rag_backend.domain.models.author_identity import (
    Closing,
    PublicHandle,
    PublicName,
    PublicSite,
)

MAX_SENT_PHOTO_CHARS = 7_500_000

SentPhoto = Annotated[
    str,
    StringConstraints(
        pattern=r"^data:image/(?:jpeg|png|webp);base64,",
        max_length=MAX_SENT_PHOTO_CHARS,
    ),
]


class PublicIdentityBody(BaseModel):
    """What the persona puts on its last slide and under its texts.

    An empty value is left out of the carousels; it is never the studio's. ``closing``
    has a sentence per language and goal, where ``{handle}`` stands for the handle.
    """

    model_config = ConfigDict(extra="forbid")

    name: PublicName = ""
    handle: PublicHandle = ""
    website: PublicSite = ""
    photo: SentPhoto | None = None
    closing: Closing = Field(default_factory=dict)


class PublicIdentityResponse(BaseModel):
    """The stored identity; ``photo`` is an address that holds the picture."""

    name: str = ""
    handle: str = ""
    website: str = ""
    photo: str | None = None
    closing: Closing = Field(default_factory=dict)


__all__ = ["PublicIdentityBody", "PublicIdentityResponse"]
