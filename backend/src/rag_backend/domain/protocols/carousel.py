"""Protocols for carousel workflow services."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol, TypedDict, runtime_checkable
from uuid import UUID

from rag_backend.domain.constants.research_enrichment import (
    MAX_WEB_SEARCH_RESULTS,
)
from rag_backend.domain.constants.url_safety import RESEARCH_TEXT_MAX_CHARS
from rag_backend.domain.constants.visual_templates import TEMPLATE_NEON_SHELL
from rag_backend.domain.models import CarouselProject, ResearchSourceType
from rag_backend.domain.models.cover_generation import CoverEditJob
from rag_backend.domain.models.picture_edit import PictureEdit
from rag_backend.domain.page_details import PageDetails


class StrategyNotFoundError(LookupError):
    """Raised when a strategy name is not found in the registry."""


@dataclass(frozen=True)
class ExportConfig:
    """Configuration for carousel slide export.

    ``policy_version`` and ``slide_count`` give the export preflight the project's
    contract and deck size, so a ranged (role) deck is checked against its own slide
    map, not the v1 one. ``template`` picks the checks of the slide template.
    ``slop_colors`` turns the slop gate on: the only colors the profile allows.
    """

    width: int = 1080
    height: int = 1350
    css_overrides: str | None = None
    quality: int = 95
    hd: bool = False
    policy_version: str | None = None
    slide_count: int | None = None
    template: str = TEMPLATE_NEON_SHELL
    slop_colors: tuple[str, ...] = ()


class ImageGenerationService(Protocol):
    """Protocol for AI image generation.

    Implementations wrap a concrete vendor SDK (Gemini, OpenAI, ...) so
    the agent pipeline can stay provider-agnostic. The caller is
    responsible for composing the final prompt (style wrapper + scene)
    before invoking `generate_image` — this protocol only handles the
    vendor call and persistence to disk. ``size`` ("1024x1536") is the shape the
    caller needs; without it the service uses its own.
    """

    async def generate_image(
        self,
        prompt: str,
        output_path: str,
        size: str | None = None,
    ) -> str: ...


class EditingImageService(ImageGenerationService, Protocol):
    """An image service that can also change a picture it is given.

    ``edit_picture`` returns the changed picture as PNG bytes and raises
    ``RuntimeError`` on any failure or timeout.
    """

    async def edit_picture(self, edit: PictureEdit) -> bytes: ...


class CoverImageEditor(Protocol):
    """Generate a slide-1 cover from the owner's reference photos (image-to-image).

    Returns the cover as PNG bytes (1080x1350); raises ``RuntimeError`` on any
    failure or timeout.
    """

    async def edit_image(self, job: CoverEditJob) -> bytes: ...


class ImageStyleStrategy(Protocol):
    """Protocol for wrapping an LLM-produced scene description with
    provider- and style-specific directives.

    Each (model, style) preset gets its own strategy so the style
    vocabulary can be tuned to what each model responds to best. The
    scene text is treated as user data and MUST appear verbatim in the
    output; the wrapper only prepends directives.
    """

    def wrap(self, scene: str, theme: Mapping[str, str]) -> str:
        """Return the final prompt for the image service.

        Args:
            scene: The LLM-generated scene description, user-owned text.
            theme: Palette dict with at minimum `primary`, `accent`,
                `background` hex strings.
        """
        ...


class CarouselExportService(Protocol):
    """Protocol for carousel HTML to image export."""

    async def export_slides(
        self,
        html_content: str,
        output_dir: str,
        config: ExportConfig | None = None,
    ) -> list[str]: ...


class ResearchTool(Protocol):
    """Protocol for web research operations."""

    async def scrape_url(
        self, url: str, most: int = RESEARCH_TEXT_MAX_CHARS
    ) -> str: ...

    async def search_web(
        self, query: str, _source_types: list[ResearchSourceType]
    ) -> list[dict[str, str]]: ...


@runtime_checkable
class PageDetailsTool(Protocol):
    """A research tool that can also tell who published a page, and when."""

    async def page_details(self, url: str) -> PageDetails: ...


@dataclass(frozen=True)
class ResearchEnrichmentParams:
    """Topic + research tool bundle for one enrichment run.

    Lives next to :class:`ResearchTool` (not in ``domain.models``) so the
    domain layer keeps zero internal import cycles. ``research_tool=None``
    disables enrichment entirely (CI, tests, or the
    ``research_enrichment_enabled`` kill switch) — sources pass through
    unchanged.

    An empty ``topic`` searches nothing and only reads the given sources. ``most`` is
    how many pages of the search are kept. ``details`` also asks each page who published
    it. ``read_most`` is how many characters of a page are read.
    """

    topic: str
    research_tool: ResearchTool | None
    most: int = MAX_WEB_SEARCH_RESULTS
    details: bool = True
    read_most: int = RESEARCH_TEXT_MAX_CHARS


class CarouselRefinementService(Protocol):
    """Protocol for carousel refinement operations (copy, design, re-export)."""

    async def re_render_slides(
        self, project_id: UUID, strategy: str | None = None
    ) -> CarouselProject: ...

    async def regenerate_slide_image(
        self,
        project_id: UUID,
        slide_number: int,
        instruction: str,
    ) -> CarouselProject: ...

    async def refine_carousel_design(
        self,
        project_id: UUID,
        instruction: str,
    ) -> CarouselProject: ...


class _RenderOptions(TypedDict, total=False):
    """Bundled render options for slide layout strategies."""

    total_slides: int
    """Total slide count for progress display."""
    language: str
    """Language code (pt, en) for localized text."""
    artwork: bool
    """False when the contract plans no generated artwork for the slide (AE-0434)."""
    full_picture: bool
    """True when the contract draws the picture on the whole slide."""


class SlideLayoutStrategy(Protocol):
    """Renders a single slide's inner HTML for a given layout format.

    Each strategy produces the content *inside* the ig-slide wrapper
    (heading, body, structured cards). The outer shell (action bar,
    counter, caption) is applied by the builder. Strategy implementations
    are stateless singletons registered at container bootstrap.
    """

    strategy_name: str
    """Unique key used in the API and registry, e.g. 'stat_card_grid'."""

    display_name: str
    """Human-readable label, e.g. 'Stat Card Grid'."""

    supported_slide_types: frozenset[str]
    """Slide types this strategy can render, e.g. {'content', 'summary'}."""

    def render(  # noqa: PLR0913 — protocol boundary: slide, project, theme, options
        self,
        slide: Mapping[str, object],
        project: CarouselProject,
        theme: Mapping[str, str],
        *,
        options: _RenderOptions | None = None,
    ) -> str:
        """Return inner HTML for a single slide.

        Args:
            slide: Structured slide data (heading, body, features, stats,
                insight, summary_points, tldr_strip, number, type).
            project: Full project metadata (watermark, creator, niche...).
            theme: Design palette dict (primary, accent, background...).
            options: Bundled render options (total_slides, language, …).
        """
        ...
