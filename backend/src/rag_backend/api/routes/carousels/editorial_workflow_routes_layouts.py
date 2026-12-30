"""What the editor must know about how the project's template draws its slides."""

from collections.abc import Mapping
from typing import cast
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.carousel_access import reload_carousel_project
from rag_backend.api.schemas.carousel_workflow import (
    DrawnSlide,
    EditorialWorkflowStateResponse,
)
from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    resolve_slide_index,
    resolve_slide_type,
)
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.etiqueta import drawn_labels
from rag_backend.application.services.carousel_template.families.registry import (
    drawn_template,
)
from rag_backend.application.services.carousel_template.identity import closing_line
from rag_backend.application.services.carousel_template.prompts import project_prompts
from rag_backend.application.services.carousel_template.role_layouts import (
    checklist_slide_numbers,
)
from rag_backend.domain.citations import CITATION_KEY, CITATION_LABEL, clean_citation
from rag_backend.domain.constants import SLIDE_TYPE_CTA
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import LOOK_KEY
from rag_backend.domain.slide_objects import VISUAL_KEY, clean_visual


def _slide_types(response: EditorialWorkflowStateResponse) -> dict[int, str]:
    """Slide number -> slide type, from the reviewed copy, else the drafts."""
    if response.localized_slides:
        return {
            slide.slide_index: slide.slide_type for slide in response.localized_slides
        }
    types: dict[int, str] = {}
    for position, draft in enumerate(response.slide_drafts, start=1):
        number = resolve_slide_index(draft, position)
        types[number] = resolve_slide_type(draft, number)
    return types


def _sources(response: EditorialWorkflowStateResponse) -> dict[int, str]:
    """Slide number -> the source its draft names."""
    found: dict[int, str] = {}
    for position, draft in enumerate(response.slide_drafts, start=1):
        cited = clean_citation(draft.get(CITATION_KEY))
        if cited is not None:
            found[resolve_slide_index(draft, position)] = cited[CITATION_LABEL]
    return found


def _slides_as_drawn(
    response: EditorialWorkflowStateResponse, language: str
) -> list[SlideDict]:
    """The reviewed copy in one language, as the template is handed it."""
    objects = {
        resolve_slide_index(draft, position): clean_visual(draft.get(VISUAL_KEY))
        for position, draft in enumerate(response.slide_drafts, start=1)
    }
    slides: list[SlideDict] = []
    for reviewed in sorted(
        response.localized_slides, key=lambda each: each.slide_index
    ):
        english = language == LANGUAGE_EN
        copy = reviewed.presentation_en if english else reviewed.presentation_pt
        slides.append(
            cast(
                SlideDict,
                {
                    **copy,
                    "number": reviewed.slide_index,
                    "type": reviewed.slide_type,
                    VISUAL_KEY: objects.get(reviewed.slide_index),
                },
            )
        )
    return slides


def _labels(
    response: EditorialWorkflowStateResponse, project: CarouselProject, language: str
) -> dict[int, tuple[str, ...]]:
    """Slide number -> the handwritten labels in its drawing."""
    if drawn_template(project) != TEMPLATE_ETIQUETA:
        return {}
    return drawn_labels(project, _slides_as_drawn(response, language), language)


def _closing_lines(
    response: EditorialWorkflowStateResponse, project: CarouselProject, language: str
) -> dict[int, str]:
    """What each slide of a deck would close it with, by slide number."""
    english = language == LANGUAGE_EN
    own: dict[int, Mapping[str, object]] = {
        each.slide_index: {
            **((each.presentation_en if english else each.presentation_pt) or {}),
            LOOK_KEY: each.look,
        }
        for each in response.localized_slides
    }
    return {
        number: closing_line(own.get(number, {}), project, language)
        for number, slide_type in _slide_types(response).items()
        if slide_type == SLIDE_TYPE_CTA
    }


def _drawn(
    response: EditorialWorkflowStateResponse, project: CarouselProject
) -> list[DrawnSlide]:
    """The closing sentence, the labels and the sources a company's slides show."""
    if project_prompts(project).pack == PROMPT_PACK_LEGACY:
        return []
    lines_pt = _closing_lines(response, project, LANGUAGE_PT)
    lines_en = _closing_lines(response, project, LANGUAGE_EN)
    types = _slide_types(response)
    sources = _sources(response)
    labels_pt = _labels(response, project, LANGUAGE_PT)
    labels_en = _labels(response, project, LANGUAGE_EN)
    drawn = [
        DrawnSlide(
            slide_index=number,
            sentence_pt=lines_pt.get(number, ""),
            sentence_en=lines_en.get(number, ""),
            source=sources.get(number, ""),
            labels_pt=[each for each in labels_pt.get(number, ()) if each],
            labels_en=[each for each in labels_en.get(number, ()) if each],
        )
        for number in sorted(types)
    ]
    return [each for each in drawn if each.sentence_pt or each.source or each.labels_pt]


def apply_checklist_slides(
    response: EditorialWorkflowStateResponse,
    project: CarouselProject,
) -> EditorialWorkflowStateResponse:
    """Mark the slides that render their items as checklist lines (WYSIWYG editing).

    It also says whether any slide takes generated artwork: a template that draws its
    own objects never stores an image, so the editor must not wait for one.
    """
    numbers = checklist_slide_numbers(project, _slide_types(response))
    return response.model_copy(
        update={
            "checklist_slide_indexes": sorted(numbers),
            "drawn_slides": _drawn(response, project),
            "takes_artwork": artwork_slide_numbers(project) != frozenset(),
        }
    )


async def with_checklist_slides(
    db: AsyncSession,
    project_id: UUID,
    response: EditorialWorkflowStateResponse,
) -> EditorialWorkflowStateResponse:
    """``apply_checklist_slides`` on the project as stored after the run.

    A response that does not compute the list would hand the client an empty one and
    wipe the checklist flags the editor holds.
    """
    project = await reload_carousel_project(db, project_id)
    return response if project is None else apply_checklist_slides(response, project)


__all__ = ["apply_checklist_slides", "with_checklist_slides"]
