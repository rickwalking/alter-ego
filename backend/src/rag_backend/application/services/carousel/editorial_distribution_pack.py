"""Orchestrate editorial distribution: captions, blog, LinkedIn, EN translations."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from uuid import UUID

from langchain_core.language_models import BaseChatModel
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.editorial_distribution_blog import (
    BlogBuildContext,
    build_blog_markdown_en_from_translations,
    build_blog_markdown_from_drafts,
)
from rag_backend.application.services.carousel.editorial_distribution_constants import (
    BLOG_LANG_ENGLISH,
    BLOG_LANG_PORTUGUESE,
    DEFAULT_UNTITLED_SLIDE_LABEL,
    OUTLINE_LEGACY_HEADING_KEY,
)
from rag_backend.application.services.carousel.editorial_distribution_generation import (
    CaptionDrafts,
    TranslationOptions,
    _generate_caption,
    _generate_en_translations,
)
from rag_backend.application.services.carousel.editorial_distribution_persist import (
    SlideDraftsContext as _SlideDraftsContext,
)
from rag_backend.application.services.carousel.editorial_distribution_persist import (
    apply_slide_drafts_to_database,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    _slide_heading,
)
from rag_backend.application.services.carousel.json_answers import JsonAnswers
from rag_backend.application.services.carousel.localized_slide_builder import (
    resolve_slide_index,
)
from rag_backend.application.services.carousel.presentation_review import (
    WORKFLOW_STATE_TRANSLATIONS_EN_KEY,
    serialize_translations_en,
)
from rag_backend.application.services.carousel.source_settling import (
    settle_sources,
    with_written,
)
from rag_backend.application.services.carousel_template.identity import (
    signature_in,
    signed_copy,
    with_texts,
)
from rag_backend.application.services.carousel_template.prompts import project_prompts
from rag_backend.application.services.linkedin_post_generator import (
    LinkedInPostGenerator,
)
from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATE_LINKEDIN_POST_EN_KEY,
    WORKFLOW_STATE_LINKEDIN_POST_PT_KEY,
)
from rag_backend.domain.content_mode import is_pov_news
from rag_backend.domain.models import CarouselProject, CarouselSlide
from rag_backend.domain.models.slide_look import LOOK_KEY, look_of
from rag_backend.domain.news_quote_cards import with_en_quote_cards
from rag_backend.domain.run_work import WORK_POSTS, RunWork, tell_work
from rag_backend.domain.source_footer import with_source_footer
from rag_backend.domain.source_lines import SourceBook
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.modules.studio_team import carousel_notes

INTRO_SLIDE_INDEX = 1


@dataclass(frozen=True)
class DistributionBuildContext:
    """Input bundle for building editorial distribution updates."""

    db: AsyncSession
    llm: BaseChatModel
    project_id: str
    outline: list[dict[str, object]]
    slide_drafts: list[dict[str, object]]
    research_summary: str = ""
    translation_answers: JsonAnswers | None = None
    book: SourceBook | None = None


def _ensure_blog_titles(
    project: CarouselProject,
    slide_drafts: list[dict[str, object]],
    translations_en: dict[int, dict[str, object]],
) -> None:
    """Derive PT/EN titles from the intro slide when none are set.

    The editorial path never called ``set_title``/``set_title_en``, so the blog H1
    fell back to the raw (often English) ``topic`` in BOTH languages. Never
    overwrite a title the user or a prior run already set.
    """
    dicts = [(i, s) for i, s in enumerate(slide_drafts, start=1) if isinstance(s, dict)]
    if not dicts:
        return
    intro = next(
        (s for i, s in dicts if resolve_slide_index(s, i) == INTRO_SLIDE_INDEX),
        dicts[0][1],
    )
    if not project.title:
        heading = _slide_heading(intro)
        if heading and heading != DEFAULT_UNTITLED_SLIDE_LABEL:
            project.set_title(heading)
    if not project.title_en:
        en = translations_en.get(resolve_slide_index(intro, INTRO_SLIDE_INDEX), {})
        en_heading = str(en.get(OUTLINE_LEGACY_HEADING_KEY) or "").strip()
        if en_heading:
            project.set_title_en(en_heading)


async def load_carousel_project(
    db: AsyncSession, project_id: str
) -> CarouselProject | None:
    """The project row as a domain entity (it carries the content-mode brief).

    Lives beside the existing inline repository construction so no new
    application -> infrastructure edge is added (import ratchet).
    """
    try:
        project_uuid = UUID(project_id)
    except ValueError:
        return None
    return await PostgresCarouselRepository(session=db).get_project_by_id(project_uuid)


async def load_carousel_slides(
    db: AsyncSession, project_id: UUID
) -> list[CarouselSlide]:
    """The saved slides of a carousel, in order."""
    return await PostgresCarouselRepository(session=db).get_slides_by_project(
        project_id
    )


async def build_editorial_distribution_updates(
    context: DistributionBuildContext,
    *,
    linkedin_generator: LinkedInPostGenerator | None = None,
) -> dict[str, object]:
    """Generate and persist distribution fields; return workflow state updates.

    The research summary is English, so only the EN blog body gets it.
    """
    repo = PostgresCarouselRepository(session=context.db)
    project = await repo.get_project_by_id(UUID(context.project_id))
    if project is None or not context.slide_drafts:
        return {}

    translations_en = await _english(context, project)
    await apply_slide_drafts_to_database(
        SlideDraftsContext(
            db=context.db,
            project_id=context.project_id,
            outline=context.outline,
            slide_drafts=context.slide_drafts,
            translations_en=translations_en,
        ),
    )

    project = await repo.get_project_by_id(UUID(context.project_id))
    if project is None:
        return {}

    _ensure_blog_titles(project, context.slide_drafts, translations_en)
    blog_title = project.title or project.topic
    blog_en_title = project.title_en or blog_title
    blog_pt = build_blog_markdown_from_drafts(
        BlogBuildContext(
            slide_drafts=context.slide_drafts,
            title=blog_title,
            outline=context.outline,
        ),
    )
    blog_en = build_blog_markdown_en_from_translations(
        BlogBuildContext(
            slide_drafts=context.slide_drafts,
            translations_en=translations_en,
            title=blog_en_title,
            research_summary=context.research_summary,
            outline=context.outline,
        ),
    )
    project.blog_markdown = blog_pt
    project.blog_translations = {
        BLOG_LANG_PORTUGUESE: blog_pt,
        BLOG_LANG_ENGLISH: blog_en or blog_pt,
    }

    notes = await carousel_notes(context.db, project)
    await tell_work(RunWork(WORK_POSTS))
    caption = await _generate_caption(
        context.llm, project, CaptionDrafts(context.slide_drafts, notes)
    )
    project.caption = _with_news_footer(project, _with_sources(context, caption))

    if linkedin_generator is not None and blog_pt.strip():
        post_pt, post_en = await linkedin_generator.generate_both(project)
        if post_pt is not None:
            project.linkedin_post_pt = post_pt.text
        if post_en is not None:
            project.linkedin_post_en = post_en.text
    _sign(project, context.slide_drafts)

    await repo.update_project(project)

    return {
        "caption": project.caption or "",
        "blog_markdown": project.blog_markdown or "",
        WORKFLOW_STATE_LINKEDIN_POST_PT_KEY: project.linkedin_post_pt or "",
        WORKFLOW_STATE_LINKEDIN_POST_EN_KEY: project.linkedin_post_en or "",
        WORKFLOW_STATE_TRANSLATIONS_EN_KEY: serialize_translations_en(translations_en),
        "translations_en": translations_en,
    }


async def _english(
    context: DistributionBuildContext, project: CarouselProject
) -> dict[int, dict[str, object]]:
    """The English slides, with true source lines and the quote cards."""
    translated = await _generate_en_translations(
        context.llm,
        context.slide_drafts,
        TranslationOptions(context.translation_answers, project_prompts(project)),
    )
    book = with_written(context.book, context.slide_drafts)
    settled = {index: settle_sources(each, book) for index, each in translated.items()}
    return _with_news_cards(project, settled, context.slide_drafts)


def _with_sources(context: DistributionBuildContext, caption: str) -> str:
    """The caption with whole addresses in its source lines."""
    book = with_written(context.book, context.slide_drafts)
    return caption if book is None else book.settle(caption, full=True)


def _sign(project: CarouselProject, drafts: list[dict[str, object]]) -> None:
    """Name the persona that wrote the carousel in its texts, never the studio.

    A name, handle or site a person wrote on the last slide wins.
    """
    project.signature = signature_in([look_of(each.get(LOOK_KEY)) for each in drafts])
    with_texts(project, partial(signed_copy, project))


def _with_news_cards(
    project: CarouselProject,
    translations_en: dict[int, dict[str, object]],
    slide_drafts: list[dict[str, object]],
) -> dict[int, dict[str, object]]:
    """A ``pov_news`` EN slide shows its quote card's ``text_en``."""
    if not is_pov_news(project.content_mode) or not project.pov_quotes:
        return translations_en
    return with_en_quote_cards(translations_en, slide_drafts, project.pov_quotes)


def _with_news_footer(project: CarouselProject, caption: str) -> str:
    """``Fontes: @handle, domain.com`` on a ``pov_news`` caption (code)."""
    if not is_pov_news(project.content_mode):
        return caption
    return with_source_footer(caption, project.pov_sources)


SlideDraftsContext = _SlideDraftsContext


__all__ = [
    "DistributionBuildContext",
    "SlideDraftsContext",
    "apply_slide_drafts_to_database",
    "build_blog_markdown_en_from_translations",
    "build_blog_markdown_from_drafts",
    "build_editorial_distribution_updates",
]
