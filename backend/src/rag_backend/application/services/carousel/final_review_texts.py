"""What is wrong with the texts a finished carousel shows.

The rules of the contract are read again on the texts as they are now, because the
stored report may be older. On top of them: a text that stops halfway on any slide, a
text in the other language, one that only one language has, and points no slide draws.
Only texts a reader sees are read: a checklist shows the title of its points and the
last slide shows its closing line.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel.copy_hygiene_text import (
    open_ending_detail,
    plain_text,
)
from rag_backend.application.services.carousel.final_review_language import (
    language_code,
)
from rag_backend.application.services.carousel.item_truncation_text import (
    item_truncation_detail,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.presentation_content_rules import (
    visible_fields,
)
from rag_backend.application.services.carousel.presentation_review import (
    validate_localized_slides,
)
from rag_backend.application.services.carousel.types import MAX_FEATURE_ITEMS
from rag_backend.application.services.carousel_template.role_layouts import (
    checklist_slide_numbers,
)
from rag_backend.application.services.carousel_template.strategies.save_checklist import (
    SAVE_CHECKLIST_MAX_ITEMS,
)
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.domain.constants.carousel import (
    LANGUAGE_EN,
    LANGUAGE_PT,
    SLIDE_TYPE_CTA,
)
from rag_backend.domain.constants.carousel_presentation import (
    SEVERITY_WARNING,
    VIOLATION_COPY_TRUNCATED,
    VIOLATION_TRANSLATION_MISSING,
    VIOLATION_TRANSLATION_SHAPE_MISMATCH,
)
from rag_backend.domain.constants.final_review_checks import (
    POINT_PORTUGUESE_MISSING,
    POINT_TOO_MANY_POINTS,
    UNFINISHED_LAST_WORDS,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.domain.slide_additions import ADDED_KEY

Record = Mapping[str, object]
_INDEX, _TYPE = "slide_index", "slide_type"
_HEADING, _BODY = "heading", "body"
_ITEM_TITLE_END, _ITEM_BODY_END = "].title", "].body"
_LISTS = ("features", "summary_points", "actions")
_PAYLOADS = {LANGUAGE_PT: PRESENTATION_PT_KEY, LANGUAGE_EN: PRESENTATION_EN_KEY}
_MISSING = {
    LANGUAGE_PT: POINT_PORTUGUESE_MISSING,
    LANGUAGE_EN: VIOLATION_TRANSLATION_MISSING,
}
_MESSAGES = {
    VIOLATION_COPY_TRUNCATED: "The text stops halfway",
    VIOLATION_TRANSLATION_MISSING: "The English text is missing",
    POINT_PORTUGUESE_MISSING: "The Portuguese text is missing",
    POINT_TOO_MANY_POINTS: "The slide does not show all of its points",
}
_LANGUAGE_MESSAGE = "The text, or a part of it, is in the other language"


@dataclass(frozen=True)
class _ShownSlide:
    """One slide as a reader sees it."""

    number: int
    record: Record
    checklist: bool

    def payload(self, language: str) -> dict[str, object]:
        """The saved copy in one language."""
        return as_dict(self.record.get(_PAYLOADS[language])) or {}

    def shows(self, field: str) -> bool:
        """Whether the template writes this text on the slide."""
        if field.startswith(ADDED_KEY) or field == CLOSING_LINE_KEY:
            return True
        if self.record.get(_TYPE) == SLIDE_TYPE_CTA:
            return False
        return not self.checklist or not field.endswith(_BODY)

    def texts(self, language: str) -> dict[str, str]:
        """The texts a reader sees in one language, by path."""
        return {
            field: text
            for field, text in visible_fields(self.payload(language))
            if text.strip() and self.shows(field)
        }

    def point(
        self, code: str, place: tuple[str | None, str]
    ) -> SlideValidationViolation:
        """A point about one text of the slide."""
        language, field = place
        return SlideValidationViolation(
            code=code,
            message=_MESSAGES.get(code, _LANGUAGE_MESSAGE),
            slide_index=self.number,
            locale=language,
            field=field,
            severity=SEVERITY_WARNING,
        )


def _stops_halfway(field: str, text: str) -> bool:
    if open_ending_detail(text):
        return True
    if not field.endswith((_ITEM_TITLE_END, _ITEM_BODY_END)):
        return False
    words = plain_text(text).split()
    return bool(item_truncation_detail(text)) or (
        len(words) > 1 and words[-1] in UNFINISHED_LAST_WORDS
    )


def _in_language(
    slide: _ShownSlide, language: str
) -> Iterator[SlideValidationViolation]:
    for field, text in slide.texts(language).items():
        if _stops_halfway(field, text):
            yield slide.point(VIOLATION_COPY_TRUNCATED, (language, field))
        if code := language_code(text, language):
            yield slide.point(code, (language, field))


def _in_one_language_only(slide: _ShownSlide) -> Iterator[SlideValidationViolation]:
    texts = {language: slide.texts(language) for language in _PAYLOADS}
    for language, code in _MISSING.items():
        other = LANGUAGE_EN if language == LANGUAGE_PT else LANGUAGE_PT
        for field in texts[other]:
            if field not in texts[language]:
                yield slide.point(code, (language, field))


def _not_drawn(slide: _ShownSlide) -> Iterator[SlideValidationViolation]:
    room = SAVE_CHECKLIST_MAX_ITEMS if slide.checklist else MAX_FEATURE_ITEMS
    for name in _LISTS:
        items = slide.payload(LANGUAGE_PT).get(name)
        if isinstance(items, list) and len(items) > room:
            yield slide.point(POINT_TOO_MANY_POINTS, (None, name))


def _by_the_contract(
    project: CarouselProject, records: Sequence[Record], languages: Sequence[str]
) -> list[SlideValidationViolation]:
    """The contract's rules on the present texts, as points to look at."""
    report = validate_localized_slides(
        [dict(record) for record in records],
        policy_version=project.presentation_policy_version,
    )
    return [
        each.model_copy(update={"severity": SEVERITY_WARNING})
        for each in report.violations
        if LANGUAGE_EN in languages
        or (
            each.locale != LANGUAGE_EN
            and each.code != VIOLATION_TRANSLATION_SHAPE_MISMATCH
        )
    ]


def _shown_slides(
    project: CarouselProject, records: Sequence[Record]
) -> list[_ShownSlide]:
    numbers = {
        number: record
        for record in records
        if isinstance(number := record.get(_INDEX), int)
    }
    types = {number: str(each.get(_TYPE) or "") for number, each in numbers.items()}
    checklists = checklist_slide_numbers(project, types)
    return [
        _ShownSlide(number, record, number in checklists)
        for number, record in sorted(numbers.items())
    ]


def text_points(
    project: CarouselProject, records: Sequence[Record]
) -> list[SlideValidationViolation]:
    """Everything wrong with the texts of the slides.

    A carousel made in Portuguese only is not asked for the English it does not have.
    """
    slides = _shown_slides(project, records)
    translated = any(slide.payload(LANGUAGE_EN) for slide in slides)
    languages = (LANGUAGE_PT, LANGUAGE_EN) if translated else (LANGUAGE_PT,)
    found = _by_the_contract(project, records, languages)
    for slide in slides:
        for language in languages:
            found.extend(_in_language(slide, language))
        if translated:
            found.extend(_in_one_language_only(slide))
        found.extend(_not_drawn(slide))
    return found


__all__ = ["text_points"]
