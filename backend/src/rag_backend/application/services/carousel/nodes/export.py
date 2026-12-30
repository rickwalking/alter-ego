"""Phase 6: bilingual slide rendering and PDF export.

Renders PT slides from the already-built HTML, and — when the slides
carry `translation_en` payloads — re-runs phase 4 for EN and renders
those too. Hero images live at `<output>/images/` and are shared by
both languages.  Relative paths are rewritten so that standard exports
(`<output>/<lang>/`) use `../images/...` and HD exports
(`<output>/<lang>/hd/`) use `../../images/...`.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from rag_backend.application.services.carousel.carousel_export_assets import (
    prepare_carousel_export_assets,
)
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.types import (
    SlideData,
    slides_data_for_language,
)
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.registry import (
    drawn_template,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
)
from rag_backend.application.services.pdf_slide_builder import PdfSlideBuilder
from rag_backend.domain.constants import (
    HD_SUBDIR_NAME,
    LANGUAGE_EN,
    LANGUAGE_PT,
    SHARED_IMAGES_DIR_NAME,
)
from rag_backend.domain.constants.creator_asset import ARTIFACT_ASSETS_DIR
from rag_backend.domain.constants.presentation_policy import (
    DEFAULT_PRESENTATION_POLICY_VERSION,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols import CarouselExportService, ExportConfig
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile import (
    GATE_BLOCKING,
    BusinessProfile,
    carousel_profile,
)
from rag_backend.modules.generation_queue.events_public import (
    EVENT_PDF_FAILED,
    EVENT_PDF_SUCCEEDED,
    MESSAGE_EXPORT,
    OUTCOME_FAILED,
    OUTCOME_SUCCEEDED,
    OUTCOME_WARNING,
    GenerationEventInput,
    record_generation_event,
    set_generation_event_project,
)

logger = get_logger()


@dataclass
class BilingualExportConfig:
    """Configuration for bilingual export operations."""

    project: CarouselProject
    slides_data: list[SlideData]
    pt_html: str
    output_dir: Path
    export: CarouselExportService
    pdf_builder: PdfSlideBuilder | None = None
    template: CarouselTemplateBuilder | None = None
    strategy_registry: SlideLayoutRegistry | None = None
    strategy_name: str | None = None
    language: str = ""
    html_content: str = ""


_UP_ONE = "../"
_UP_TWO = "../../"
_PHASE_EXPORT = "export"
_ERROR_HD_EXPORT = "hd_export_failed"
_ERROR_PDF_BUILD = "pdf_build_failed"
_ERROR_SLIDES_EXPORT = "slides_export_failed"


def rewrite_asset_paths(html: str, up: str) -> str:
    """Point ``images/`` and ``assets/`` at the export root from a language dir.

    The slides are exported from ``<output>/<lang>/`` (HD: ``<lang>/hd/``);
    adds ``assets/`` so the POV slide-1 photo and uploaded avatars,
    staged under ``<output>/assets/creators/``, resolve too.
    """
    for directory in (SHARED_IMAGES_DIR_NAME, ARTIFACT_ASSETS_DIR):
        for opener in ('src="', "src='", 'url("', "url('"):
            html = html.replace(f"{opener}{directory}/", f"{opener}{up}{directory}/")
    return html


def _elapsed_ms(started: datetime) -> int:
    return max(0, round((datetime.now(UTC) - started).total_seconds() * 1000))


def _slop_colors(profile: BusinessProfile) -> tuple[str, ...]:
    """The profile's colors when it blocks generic visuals; none otherwise."""
    if profile.gates.slop != GATE_BLOCKING:
        return ()
    return (*profile.visual.palette.values(), *profile.visual.shades.values())


async def render_language(
    config: BilingualExportConfig,
) -> None:
    """Export a single language's slide JPGs + PDF into `<output>/<lang>/`.

    HD slides (2160x2700, for archive and retina) are exported too, non-blocking: if HD
    fails the standard slides are still available. The standard and HD exports run
    one after the other, and the PIL asset preparation and the img2pdf build run in a
    worker thread so the event loop keeps serving requests.
    """
    started_at = datetime.now(UTC)
    set_generation_event_project(str(config.project.id))
    lang_dir = config.output_dir / config.language
    lang_dir.mkdir(parents=True, exist_ok=True)
    if config.language == LANGUAGE_PT:
        await asyncio.to_thread(
            prepare_carousel_export_assets, config.output_dir, config.project
        )

    standard_html = rewrite_asset_paths(config.html_content, _UP_ONE)
    hd_html = rewrite_asset_paths(config.html_content, _UP_TWO)

    profile = carousel_profile(config.project)
    standard = ExportConfig(
        policy_version=config.project.presentation_policy_version,
        slide_count=len(config.slides_data) or config.project.slide_count,
        template=drawn_template(config.project),
        slop_colors=_slop_colors(profile),
    )
    try:
        slide_paths = await config.export.export_slides(
            html_content=standard_html,
            output_dir=str(lang_dir),
            config=standard,
        )
    except Exception as exc:
        await record_generation_event(
            GenerationEventInput(
                event_type=EVENT_PDF_FAILED,
                outcome=OUTCOME_FAILED,
                phase=_PHASE_EXPORT,
                occurred_at=datetime.now(UTC),
                duration_ms=_elapsed_ms(started_at),
                error_code=_ERROR_SLIDES_EXPORT,
                message_code=MESSAGE_EXPORT,
                details={"language": config.language, "error_type": type(exc).__name__},
            )
        )
        raise
    try:
        hd_dir = lang_dir / HD_SUBDIR_NAME
        hd_dir.mkdir(parents=True, exist_ok=True)
        await config.export.export_slides(
            html_content=hd_html,
            output_dir=str(hd_dir),
            config=replace(standard, hd=True),
        )
    except Exception as exc:
        logger.warning(
            "hd_export_failed",
            project_id=str(config.project.id),
            language=config.language,
            exc_info=True,
        )
        await record_generation_event(
            GenerationEventInput(
                event_type=EVENT_PDF_FAILED,
                outcome=OUTCOME_WARNING,
                phase=_PHASE_EXPORT,
                occurred_at=datetime.now(UTC),
                duration_ms=_elapsed_ms(started_at),
                error_code=_ERROR_HD_EXPORT,
                message_code=MESSAGE_EXPORT,
                details={"language": config.language, "error_type": type(exc).__name__},
            )
        )
    if config.pdf_builder is None or not slide_paths:
        return
    try:
        pdf_path = await asyncio.to_thread(
            config.pdf_builder.build,
            slide_paths=slide_paths,
            output_dir=str(lang_dir),
        )
    except (ValueError, FileNotFoundError, OSError) as exc:
        logger.warning(
            "carousel_pdf_build_failed",
            project_id=str(config.project.id),
            language=config.language,
            error=str(exc),
        )
        await record_generation_event(
            GenerationEventInput(
                event_type=EVENT_PDF_FAILED,
                outcome=OUTCOME_FAILED,
                phase=_PHASE_EXPORT,
                occurred_at=datetime.now(UTC),
                duration_ms=_elapsed_ms(started_at),
                error_code=_ERROR_PDF_BUILD,
                message_code=MESSAGE_EXPORT,
                details={"language": config.language, "error_type": type(exc).__name__},
            )
        )
        return
    if config.language == LANGUAGE_EN:
        config.project.pdf_path_en = pdf_path
    else:
        config.project.pdf_path = pdf_path
    await record_generation_event(
        GenerationEventInput(
            event_type=EVENT_PDF_SUCCEEDED,
            outcome=OUTCOME_SUCCEEDED,
            phase=_PHASE_EXPORT,
            occurred_at=datetime.now(UTC),
            duration_ms=_elapsed_ms(started_at),
            message_code=MESSAGE_EXPORT,
            details={"language": config.language, "page_count": len(slide_paths)},
        )
    )


async def run_bilingual_export(
    config: BilingualExportConfig,
) -> None:
    """Render PT slides, then EN slides when translations exist."""
    pt_config = replace(config, language=LANGUAGE_PT, html_content=config.pt_html)
    await render_language(pt_config)

    en_available = any(s.translation_en for s in config.slides_data)
    if not en_available:
        return

    policy = load_presentation_policy(
        config.project.presentation_policy_version
        or DEFAULT_PRESENTATION_POLICY_VERSION
    )
    en_slides = slides_data_for_language(
        config.slides_data, LANGUAGE_EN, policy.intentional_lowercase_allowlist
    )
    en_html = run_design(
        config.project,
        en_slides,
        template=config.template,  # type: ignore[arg-type]
        language=LANGUAGE_EN,
        strategy_registry=config.strategy_registry,
        strategy_name=config.strategy_name,
    )
    en_config = replace(config, language=LANGUAGE_EN, html_content=en_html)
    await render_language(en_config)
