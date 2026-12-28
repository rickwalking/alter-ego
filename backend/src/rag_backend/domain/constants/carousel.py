"""Carousel pipeline constants —
statuses, slide types, dimensions, languages, image presets.

``CAROUSEL_SLIDES_CONFIG_FORMAT`` is the persisted deck size after drafting
(``7_slides``, ``9_slides``). Prompt versions: v4 adds cross-slide sibling context,
imperative rework framing, a previous-draft diff channel and a live model config; v5
requires ``long_form_notes`` so the carousel blog is not H1-only; v6 requires sentence
case (proper nouns kept) and a body on every non-CTA slide; v7 is the Radar IA
generation (caption first: hook on line 1, 3-5 hashtags, one CTA); v8 translations also
cover ``tldr_strip`` and item texts; v9 translations write EN emphasis as ``<strong>``
only and never echo locale markers or field labels. PT slides say "Deslize", not
"Swipe". Flat editorial is the light counterpart of the neon preset, paired with the
light palettes, and the default style. ``pov_editorial`` ("Foto + Editorial") is for
Ponto de Vista decks: slide 1 is the owner's photo and only the point slides get an
illustration, which also cuts image spend. All image generation routes through OpenAI
(production has no Gemini key), so every supported combo uses it; the startup guard
checks the default and the creation guard rejects a combo whose provider has no API key
at project creation, before any workflow spend. Its error carries a stable prefix
clients can branch on.
"""

from rag_backend.domain.constants.carousel_themes import (
    AUTO_ROTATION_THEME_KEYS,
    BRAND_KEYWORDS,
    BRAND_PALETTES,
    CAROUSEL_THEMES,
    LIGHT_THEME_KEYS,
    THEME_CATEGORY_KEYWORDS,
)

CAROUSEL_STATUS_PENDING = "pending"
CAROUSEL_STATUS_RESEARCHING = "researching"
CAROUSEL_STATUS_DRAFTING = "drafting"
CAROUSEL_STATUS_DESIGNING = "designing"
CAROUSEL_STATUS_GENERATING_IMAGES = "generating_images"
CAROUSEL_STATUS_EXPORTING = "exporting"
CAROUSEL_STATUS_COMPLETED = "completed"
CAROUSEL_STATUS_FAILED = "failed"

VALID_CAROUSEL_STATUSES = {
    CAROUSEL_STATUS_PENDING,
    CAROUSEL_STATUS_RESEARCHING,
    CAROUSEL_STATUS_DRAFTING,
    CAROUSEL_STATUS_DESIGNING,
    CAROUSEL_STATUS_GENERATING_IMAGES,
    CAROUSEL_STATUS_EXPORTING,
    CAROUSEL_STATUS_COMPLETED,
    CAROUSEL_STATUS_FAILED,
}

SLIDE_TYPE_INTRO = "intro"
SLIDE_TYPE_SUMMARY = "summary"
SLIDE_TYPE_CONTENT = "content"
SLIDE_TYPE_CLOSING = "closing"
SLIDE_TYPE_CTA = "cta"

CAROUSEL_ASPECT_RATIO = "1080x1350"
CAROUSEL_WIDTH = 1080
CAROUSEL_HEIGHT = 1350

CAROUSEL_DEFAULT_LANGUAGE = "pt-BR"

CAROUSEL_DEFAULT_SLIDES_CONFIG = "1 intro, 1 summary, 3 content, 1 closing, 1 cta"
CAROUSEL_SLIDES_CONFIG_SEVEN = "7_slides"
CAROUSEL_SLIDES_CONFIG_FORMAT = "{count}_slides"

TEMPLATE_VERSION_V1 = "v1"
TEMPLATE_VERSION_V2 = "v2"
CAROUSEL_PROMPT_VERSION_V3 = "v3"
CAROUSEL_PROMPT_VERSION_V6 = "v6"
DEFAULT_TEMPLATE_VERSION = TEMPLATE_VERSION_V2
DEFAULT_CAROUSEL_PROMPT_VERSION = "v2"

LANGUAGE_PT = "pt"
LANGUAGE_EN = "en"

SWIPE_TEXT_PT = "Deslize \u2192"
SWIPE_TEXT_EN = "Swipe \u2192"

RESEARCH_SOURCE_TWITTER = "twitter"
RESEARCH_SOURCE_BLOG = "blog"
RESEARCH_SOURCE_REDDIT = "reddit"
RESEARCH_SOURCE_GITHUB = "github"
RESEARCH_SOURCE_NEWS = "news"
RESEARCH_SOURCE_DOCUMENTATION = "documentation"

VALID_RESEARCH_SOURCE_TYPES = {
    RESEARCH_SOURCE_TWITTER,
    RESEARCH_SOURCE_BLOG,
    RESEARCH_SOURCE_REDDIT,
    RESEARCH_SOURCE_GITHUB,
    RESEARCH_SOURCE_NEWS,
    RESEARCH_SOURCE_DOCUMENTATION,
}

IMAGE_MODEL_GEMINI = "gemini"
IMAGE_MODEL_OPENAI = "openai"

VALID_IMAGE_MODELS: set[str] = {IMAGE_MODEL_GEMINI, IMAGE_MODEL_OPENAI}

IMAGE_STYLE_COMIC_NEON = "comic_neon"
IMAGE_STYLE_CINEMATIC = "cinematic"
IMAGE_STYLE_HYPERREAL = "hyperreal"
IMAGE_STYLE_NEO_ANIME = "neo_anime"
IMAGE_STYLE_FLAT_EDITORIAL = "flat_editorial"
IMAGE_STYLE_POV_EDITORIAL = "pov_editorial"
IMAGE_STYLE_PHOTO_EDITORIAL = "photo_editorial"

VALID_IMAGE_STYLES: set[str] = {
    IMAGE_STYLE_COMIC_NEON,
    IMAGE_STYLE_CINEMATIC,
    IMAGE_STYLE_HYPERREAL,
    IMAGE_STYLE_NEO_ANIME,
    IMAGE_STYLE_FLAT_EDITORIAL,
    IMAGE_STYLE_POV_EDITORIAL,
    IMAGE_STYLE_PHOTO_EDITORIAL,
}

IMAGE_MODEL_DEFAULT = IMAGE_MODEL_OPENAI
IMAGE_STYLE_DEFAULT = IMAGE_STYLE_FLAT_EDITORIAL

HD_SUBDIR_NAME = "hd"
SHARED_IMAGES_DIR_NAME = "images"
SLIDE_FILENAME_PREFIX = "slide_"
SLIDE_IMAGE_EXTENSION = ".jpg"
IMAGE_FORMAT_JPEG = "JPEG"
IMAGE_FORMAT_JPEG_LOWER = "jpeg"
IMAGE_FORMAT_PNG = "PNG"
IMAGE_FORMAT_WEBP = "WEBP"

ERR_IMAGE_PROVIDER_UNCONFIGURED = (
    "image_provider_unconfigured: image provider {!r} has no API key configured "
    "on this deployment; choose a preset backed by a configured provider"
)

SUPPORTED_IMAGE_COMBOS: set[tuple[str, str]] = {
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_COMIC_NEON),
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_CINEMATIC),
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_HYPERREAL),
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_NEO_ANIME),
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_FLAT_EDITORIAL),
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_POV_EDITORIAL),
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_PHOTO_EDITORIAL),
}

__all__ = [
    "AUTO_ROTATION_THEME_KEYS",
    "BRAND_KEYWORDS",
    "BRAND_PALETTES",
    "CAROUSEL_ASPECT_RATIO",
    "CAROUSEL_DEFAULT_LANGUAGE",
    "CAROUSEL_DEFAULT_SLIDES_CONFIG",
    "CAROUSEL_HEIGHT",
    "CAROUSEL_PROMPT_VERSION_V3",
    "CAROUSEL_PROMPT_VERSION_V6",
    "CAROUSEL_SLIDES_CONFIG_FORMAT",
    "CAROUSEL_SLIDES_CONFIG_SEVEN",
    "CAROUSEL_STATUS_COMPLETED",
    "CAROUSEL_STATUS_DESIGNING",
    "CAROUSEL_STATUS_DRAFTING",
    "CAROUSEL_STATUS_EXPORTING",
    "CAROUSEL_STATUS_FAILED",
    "CAROUSEL_STATUS_GENERATING_IMAGES",
    "CAROUSEL_STATUS_PENDING",
    "CAROUSEL_STATUS_RESEARCHING",
    "CAROUSEL_THEMES",
    "CAROUSEL_WIDTH",
    "DEFAULT_CAROUSEL_PROMPT_VERSION",
    "DEFAULT_TEMPLATE_VERSION",
    "ERR_IMAGE_PROVIDER_UNCONFIGURED",
    "HD_SUBDIR_NAME",
    "IMAGE_FORMAT_JPEG",
    "IMAGE_FORMAT_JPEG_LOWER",
    "IMAGE_FORMAT_PNG",
    "IMAGE_FORMAT_WEBP",
    "IMAGE_MODEL_DEFAULT",
    "IMAGE_MODEL_GEMINI",
    "IMAGE_MODEL_OPENAI",
    "IMAGE_STYLE_CINEMATIC",
    "IMAGE_STYLE_COMIC_NEON",
    "IMAGE_STYLE_DEFAULT",
    "IMAGE_STYLE_FLAT_EDITORIAL",
    "IMAGE_STYLE_HYPERREAL",
    "IMAGE_STYLE_NEO_ANIME",
    "IMAGE_STYLE_PHOTO_EDITORIAL",
    "IMAGE_STYLE_POV_EDITORIAL",
    "LANGUAGE_EN",
    "LANGUAGE_PT",
    "LIGHT_THEME_KEYS",
    "RESEARCH_SOURCE_BLOG",
    "RESEARCH_SOURCE_DOCUMENTATION",
    "RESEARCH_SOURCE_GITHUB",
    "RESEARCH_SOURCE_NEWS",
    "RESEARCH_SOURCE_REDDIT",
    "RESEARCH_SOURCE_TWITTER",
    "SHARED_IMAGES_DIR_NAME",
    "SLIDE_FILENAME_PREFIX",
    "SLIDE_IMAGE_EXTENSION",
    "SLIDE_TYPE_CLOSING",
    "SLIDE_TYPE_CONTENT",
    "SLIDE_TYPE_CTA",
    "SLIDE_TYPE_INTRO",
    "SLIDE_TYPE_SUMMARY",
    "SUPPORTED_IMAGE_COMBOS",
    "SWIPE_TEXT_EN",
    "SWIPE_TEXT_PT",
    "TEMPLATE_VERSION_V1",
    "TEMPLATE_VERSION_V2",
    "THEME_CATEGORY_KEYWORDS",
    "VALID_CAROUSEL_STATUSES",
    "VALID_IMAGE_MODELS",
    "VALID_IMAGE_STYLES",
    "VALID_RESEARCH_SOURCE_TYPES",
]
