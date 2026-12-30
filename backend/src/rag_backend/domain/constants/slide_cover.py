"""Constants for the GrokBot slide-1 cover (ADR-0024).

GrokBot uploads a cover through ``POST /api/autopilot/assets``; the owner may
switch slide 1 to it on Telegram. Two kinds: an ``ai_image`` renders
full-bleed under the title, a ``screenshot`` renders as a framed card with a
source credit. The upload codes below are the public contract
(``docs/architecture/grokbot-cover-asset.md``); never rename them.

An ``ai_image`` is centre-cropped to 4:5 and must then be at least 1080x1350
(it is scaled down to exactly that); a screenshot keeps its aspect and needs
600 px of width. Both share the creator-asset maxima. At render time a staged
cover whose file is gone fails slide 1 loudly. A screenshot credit reads
``@handle · X`` for an X post, otherwise the domain.

The autopilot adds two kinds of its own (ADR-0043), which nobody can upload: a
``photo`` of a free library, with its author and licence, and a ``designed`` cover it
draws itself. Both render full-bleed, cut to 4:5; a photo may be a little smaller.
"""

from __future__ import annotations

COVER_KIND_AI_IMAGE = "ai_image"
COVER_KIND_SCREENSHOT = "screenshot"
COVER_KIND_PHOTO = "photo"
COVER_KIND_DESIGNED = "designed"
COVER_UPLOAD_KINDS: frozenset[str] = frozenset({
    COVER_KIND_AI_IMAGE,
    COVER_KIND_SCREENSHOT,
})
COVER_FOUND_KINDS: frozenset[str] = frozenset({COVER_KIND_PHOTO, COVER_KIND_DESIGNED})
COVER_KINDS: frozenset[str] = COVER_UPLOAD_KINDS | COVER_FOUND_KINDS
COVER_KIND_MAX_CHARS = 16

ERR_COVER_ASSET_TOO_LARGE = "asset_too_large"
ERR_COVER_ASSET_TOO_SMALL = "asset_too_small"
ERR_COVER_ASSET_TYPE_UNSUPPORTED = "asset_type_unsupported"
ERR_COVER_ASSET_KIND_INVALID = "asset_kind_invalid"
ERR_COVER_ASSET_SOURCE_MISSING = "asset_source_missing"

COVER_AI_RATIO_WIDTH = 4
COVER_AI_RATIO_HEIGHT = 5
COVER_AI_MIN_WIDTH = 1080
COVER_AI_MIN_HEIGHT = 1350
COVER_PHOTO_MIN_WIDTH = 680
COVER_PHOTO_MIN_HEIGHT = 850
COVER_SCREENSHOT_MIN_WIDTH = 600

COVER_PURPOSE_CAROUSEL = "carousel_cover"
COVER_PURPOSE_REEL = "reel_cover"
COVER_PURPOSES: frozenset[str] = frozenset({COVER_PURPOSE_CAROUSEL, COVER_PURPOSE_REEL})
COVER_PURPOSE_MAX_CHARS = 16
REEL_COVER_WIDTH = 1080
REEL_COVER_HEIGHT = 1920
REEL_COVER_RATIO_TOLERANCE = 0.01
ERR_COVER_ASSET_PURPOSE_INVALID = "asset_purpose_invalid"
ERR_COVER_ASSET_RATIO_INVALID = "asset_ratio_invalid"

ERR_SLIDE_COVER_UNREADABLE = "slide_cover_unreadable"

SLIDE_COVER_KEY_ASSET_ID = "asset_id"
SLIDE_COVER_KEY_KIND = "kind"
SLIDE_COVER_KEY_STAGED_PATH = "staged_path"
SLIDE_COVER_KEY_CREDIT = "credit"
SLIDE_COVER_KEY_AUTHOR = "author"
SLIDE_COVER_KEY_LICENCE = "licence"
SLIDE_COVER_KEY_PAGE = "page"

COVER_CREDIT_X_TEMPLATE = "@{handle} · X"
COVER_CREDIT_WWW_PREFIX = "www."

__all__ = [
    "COVER_AI_MIN_HEIGHT",
    "COVER_AI_MIN_WIDTH",
    "COVER_AI_RATIO_HEIGHT",
    "COVER_AI_RATIO_WIDTH",
    "COVER_CREDIT_WWW_PREFIX",
    "COVER_CREDIT_X_TEMPLATE",
    "COVER_FOUND_KINDS",
    "COVER_KINDS",
    "COVER_KIND_AI_IMAGE",
    "COVER_KIND_DESIGNED",
    "COVER_KIND_MAX_CHARS",
    "COVER_KIND_PHOTO",
    "COVER_KIND_SCREENSHOT",
    "COVER_PHOTO_MIN_HEIGHT",
    "COVER_PHOTO_MIN_WIDTH",
    "COVER_PURPOSES",
    "COVER_PURPOSE_CAROUSEL",
    "COVER_PURPOSE_MAX_CHARS",
    "COVER_PURPOSE_REEL",
    "COVER_SCREENSHOT_MIN_WIDTH",
    "COVER_UPLOAD_KINDS",
    "ERR_COVER_ASSET_KIND_INVALID",
    "ERR_COVER_ASSET_PURPOSE_INVALID",
    "ERR_COVER_ASSET_RATIO_INVALID",
    "ERR_COVER_ASSET_SOURCE_MISSING",
    "ERR_COVER_ASSET_TOO_LARGE",
    "ERR_COVER_ASSET_TOO_SMALL",
    "ERR_COVER_ASSET_TYPE_UNSUPPORTED",
    "ERR_SLIDE_COVER_UNREADABLE",
    "REEL_COVER_HEIGHT",
    "REEL_COVER_RATIO_TOLERANCE",
    "REEL_COVER_WIDTH",
    "SLIDE_COVER_KEY_ASSET_ID",
    "SLIDE_COVER_KEY_AUTHOR",
    "SLIDE_COVER_KEY_CREDIT",
    "SLIDE_COVER_KEY_KIND",
    "SLIDE_COVER_KEY_LICENCE",
    "SLIDE_COVER_KEY_PAGE",
    "SLIDE_COVER_KEY_STAGED_PATH",
]
