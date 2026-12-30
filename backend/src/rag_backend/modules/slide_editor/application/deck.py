"""The carousel an editor opens: its project, slides, copy and stage."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    SlideDataFromDraftInput,
    _slide_data_from_draft,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    CarouselPresentationPolicy,
)
from rag_backend.application.services.carousel.presentation_review import (
    WORKFLOW_STATE_LOCALIZED_SLIDES_KEY,
    resolve_presentation_review_from_state,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel.slide_copy_casing import (
    repair_slide_data_casing,
)
from rag_backend.application.services.carousel.types import SlideData, unpack_extras
from rag_backend.domain.carousel_files import misses_files
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
)
from rag_backend.domain.constants.content_feedback import (
    STATE_FIELD_CONTENT_ARTIFACTS_PARKED,
)
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.modules.slide_editor.application.closing import (
    with_closing_lines,
    write_closing_lines,
)
from rag_backend.modules.slide_editor.application.drafts import CurrentSlides
from rag_backend.modules.slide_editor.application.source_lines import (
    with_source_lines,
    write_source_lines,
)
from rag_backend.modules.slide_editor.application.work import (
    Record,
    fingerprint,
    record_index,
    records_with_work,
    work_from_records,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_SLIDES_NOT_READY,
    EditorStage,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideWork,
)

_SLIDE_TYPE = "slide_type"
_CURRENT_PHASE = "current_phase"
_STAGES = {
    PHASE_CONTENT: EditorStage.REVIEW,
    PHASE_DESIGN: EditorStage.REVIEW,
    PHASE_IMAGES: EditorStage.PICTURES,
}


@dataclass(frozen=True)
class CarouselSource:
    """What is stored of the carousel: its rows and the state of its workflow."""

    project: CarouselProject
    rows: Sequence[CarouselSlide]
    state: Mapping[str, object]


@dataclass(frozen=True)
class EditorDeck:
    """The carousel's own slides, before any draft."""

    source: CarouselSource
    stage: EditorStage
    records: tuple[Record, ...]

    @property
    def project(self) -> CarouselProject:
        """The carousel."""
        return self.source.project

    @property
    def texts_are_written(self) -> bool:
        """Whether an approval that runs now leaves the texts as they are.

        The writing step runs again after its approval and then finds its texts kept;
        without that mark it writes new ones. The steps after it never write.
        """
        state = self.source.state
        return (
            state.get(_CURRENT_PHASE) != PHASE_CONTENT
            or state.get(STATE_FIELD_CONTENT_ARTIFACTS_PARKED) is True
        )

    @property
    def finished(self) -> bool:
        """Whether the slides are the carousel's own, with files or waiting for them."""
        return self.stage is EditorStage.FINISHED

    @cached_property
    def policy(self) -> CarouselPresentationPolicy:
        """The contract the slides are checked against."""
        return project_policy(self.project)

    @cached_property
    def current(self) -> CurrentSlides:
        """The slides an editor starts from; those of finished files are approved."""
        slides = work_from_records(self.records, approved=self.finished)
        offered = with_closing_lines(slides, self.records, self.project)
        offered = with_source_lines(offered, self.records, self.project)
        return CurrentSlides(offered, fingerprint(slides))

    @cached_property
    def languages(self) -> tuple[str, ...]:
        """The languages the files are made in."""
        translated = any(as_dict(r.get(PRESENTATION_EN_KEY)) for r in self.records)
        return (LANGUAGE_PT, LANGUAGE_EN) if translated else (LANGUAGE_PT,)

    def records_of(self, slides: Sequence[SlideWork]) -> list[Record]:
        """The slide records with the work of ``slides``."""
        records = records_with_work(self.records, slides)
        records = write_closing_lines(records, slides, self.project)
        return write_source_lines(records, slides, self.project)

    def slide_data(self, slides: Sequence[SlideWork]) -> list[SlideData]:
        """What the renderer receives for ``slides``, as it does for the final files."""
        records = self.records_of(slides)
        if self.finished:
            by_index = {record_index(record): record for record in records}
            return [
                unpack_extras(slide_with_copy(row, by_index[row.slide_number]))
                for row in self.source.rows
            ]
        return [
            repair_slide_data_casing(
                _slide_data_from_draft(
                    SlideDataFromDraftInput(
                        draft=record,
                        slide_number=record_index(record),
                        slide_type=str(record.get(_SLIDE_TYPE) or ""),
                        translations_en={},
                    )
                ),
                self.policy,
            )
            for record in records
        ]


def _finished_records(rows: Sequence[CarouselSlide]) -> tuple[Record, ...]:
    """The records of stored slides; without English when none was translated.

    A slide without a translation reads its English from the Portuguese, which would
    offer texts the files never show.
    """
    records = localized_from_slides(list(rows))
    if not any(unpack_extras(row).translation_en for row in rows):
        for record in records:
            record.pop(PRESENTATION_EN_KEY, None)
    return tuple(records)


def _was_sent_back(source: CarouselSource) -> bool:
    """Whether the final review sent the carousel back to its slides.

    Its earlier files stay, so its status goes on saying that it is completed. The row
    has to agree with the workflow: the stored workflow of an older finished carousel
    may have stopped before its end.
    """
    phases = (source.project.current_phase, source.state.get(_CURRENT_PHASE))
    return all(phase in _STAGES for phase in phases)


def open_deck(source: CarouselSource) -> EditorDeck:
    """The deck of a carousel whose slides are written.

    One whose files could not be made opens too: a slide may be the reason. One that was
    sent back opens like before its first files, with the texts its workflow has now.
    """
    project = source.project
    written = project.status == CarouselStatus.COMPLETED or misses_files(project)
    if written and source.rows and not _was_sent_back(source):
        return EditorDeck(source, EditorStage.FINISHED, _finished_records(source.rows))
    stage = _STAGES.get(str(source.state.get(_CURRENT_PHASE) or ""))
    if stage is None:
        raise EditorRefusalError(CODE_SLIDES_NOT_READY)
    review = resolve_presentation_review_from_state(source.state)
    raw = review.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)
    found = [each for each in (raw if isinstance(raw, list) else []) if each]
    if not found:
        raise EditorRefusalError(CODE_SLIDES_NOT_READY)
    return EditorDeck(source, stage, tuple(dict(each) for each in found))


__all__ = ["CarouselSource", "EditorDeck", "open_deck"]
