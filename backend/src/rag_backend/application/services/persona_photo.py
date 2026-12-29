"""The photo a persona signs with, kept small enough to travel with a carousel."""

from __future__ import annotations

import base64
import binascii
from io import BytesIO

from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetUpload,
    CreatorAssetValidationError,
    validate_and_normalize_creator_asset,
)
from rag_backend.domain.constants.creator_asset import ERR_CREATOR_ASSET_DECODE_FAILED

_SIDE = 320
_QUALITY = 85
_ALPHA_MODE = "RGBA"
_PAPER = (255, 255, 255)
_JPEG_URL = "data:image/jpeg;base64,"


def persona_photo(sent: str) -> str:
    """The sent picture, a data address, as a small square JPEG in a data address.

    Raises ``CreatorAssetValidationError`` for anything that is no usable picture.
    """
    head, _, body = sent.partition(";base64,")
    try:
        content = base64.b64decode(body, validate=True)
    except (binascii.Error, ValueError):
        raise CreatorAssetValidationError(ERR_CREATOR_ASSET_DECODE_FAILED) from None
    upload = CreatorAssetUpload(content, head.removeprefix("data:"), (_SIDE, _SIDE))
    return _JPEG_URL + _square(validate_and_normalize_creator_asset(upload).webp_bytes)


def _square(picture: bytes) -> str:
    from PIL import Image, ImageOps

    with Image.open(BytesIO(picture)) as image:
        square = ImageOps.fit(image, (_SIDE, _SIDE))
        if square.mode == _ALPHA_MODE:
            paper = Image.new("RGB", square.size, _PAPER)
            paper.paste(square, mask=square.getchannel("A"))
            square = paper
        written = BytesIO()
        square.save(written, "JPEG", quality=_QUALITY)
    return base64.b64encode(written.getvalue()).decode("ascii")


__all__ = ["persona_photo"]
