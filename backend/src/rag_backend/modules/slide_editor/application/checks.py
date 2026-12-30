"""What holds a slide, from the checks every carousel already passes."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from rag_backend.application.services.carousel.claims_gate import (
    slide_violations,
    unsourced_law,
)
from rag_backend.application.services.carousel.copy_budget_limits import (
    FieldLimit,
    LimitScope,
    field_limit,
    role_at,
)
from rag_backend.application.services.carousel.localized_slide_builder import as_dict
from rag_backend.application.services.carousel.presentation_review import (
    validate_localized_slides,
)
from rag_backend.domain.citations import CITATION_LABEL_MAX_CHARS, SOURCE_LINE_KEY
from rag_backend.domain.constants.carousel import LANGUAGE_EN, SLIDE_TYPE_CTA
from rag_backend.domain.constants.carousel_presentation import (
    VIOLATION_TRANSLATION_MISSING,
    VIOLATION_TRANSLATION_SHAPE_MISMATCH,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_CLAIM_RULES
from rag_backend.domain.models.carousel_presentation import (
    SlideValidationViolation,
)
from rag_backend.domain.slide_additions import ADDED_KEY
from rag_backend.domain.slide_objects import LABEL_MAX_CHARS
from rag_backend.modules.slide_editor.application.closing import (
    empty_closing_lines,
    missing_signature,
)
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.labels import (
    is_label,
    label_paths,
    too_long,
)
from rag_backend.modules.slide_editor.application.lists import (
    PAYLOAD_KEYS,
    empty_points,
    list_paths,
)
from rag_backend.modules.slide_editor.application.source_lines import (
    empty_source_lines,
    long_source_lines,
)
from rag_backend.modules.slide_editor.application.work import record_index
from rag_backend.modules.slide_editor.constants import (
    CODE_HANDLE_MISSING,
    CODE_LABEL_TOO_LONG,
    CODE_LINE_EMPTY,
    CODE_NAME_MISSING,
    CODE_POINT_EMPTY,
    CODE_SOURCE_EMPTY,
    CODE_SOURCE_TOO_LONG,
    CODE_TOO_MANY_POINTS,
    DRAWN_POINTS,
    MAX_LIST_POINTS,
)
from rag_backend.modules.slide_editor.domain.models import (
    SlideIssue,
    SlidesHeldError,
    SlideWork,
)

_SLIDE_TYPE = "slide_type"
_POINT_EMPTY = "This point has no text"
_LINE_EMPTY = "The closing line has no text"
_SOURCE_EMPTY = "The source has no name"
_SOURCE_TOO_LONG = f"A source has at most {CITATION_LABEL_MAX_CHARS} characters"
_TOO_MANY_POINTS = f"A slide draws {DRAWN_POINTS} points of a list"
_LABEL_TOO_LONG = f"A label has at most {LABEL_MAX_CHARS} characters"
_ABOUT_BOTH_LANGUAGES = frozenset({
    VIOLATION_TRANSLATION_MISSING,
    VIOLATION_TRANSLATION_SHAPE_MISMATCH,
})
_NOT_SIGNED = {
    "name": (CODE_NAME_MISSING, "The persona has no public name"),
    "handle": (CODE_HANDLE_MISSING, "The persona has no handle"),
}
SlideLimits = dict[str, dict[str, FieldLimit]]


def slide_issues(
    deck: EditorDeck, slides: Sequence[SlideWork]
) -> tuple[SlideIssue, ...]:
    """Everything the validator, the claim rules and the slop gate find.

    A law stated without a source is a warning; a person says whether it needs one.

    A deck made in Portuguese only is not held for the English it does not have.
    """
    records, state = deck.records_of(slides), deck.source.state
    report = validate_localized_slides(
        records, policy_version=deck.project.presentation_policy_version
    )
    judged = (
        [*slide_violations(state, records), *unsourced_law(state, records)]
        if state.get(STATE_FIELD_CLAIM_RULES)
        else []
    )
    found = tuple(
        SlideIssue(
            code=each.code,
            message=each.message,
            slide_index=each.slide_index,
            locale=each.locale,
            field=each.field,
            blocking=each.is_blocker,
        )
        for each in (*report.violations, *judged)
        if LANGUAGE_EN in deck.languages or not _about_english(each)
    )
    empty = _in_points(slides, deck.languages)
    named = {
        (each.slide_index, each.locale, each.field)
        for each in empty
        if each.code == CODE_POINT_EMPTY
    }
    kept = [
        each
        for each in found
        if each.code != VIOLATION_TRANSLATION_MISSING
        or (each.slide_index, each.locale, each.field) not in named
    ]
    return (*kept, *empty, *_not_drawn(deck, slides), *_unsigned(deck, slides))


def _unsigned(deck: EditorDeck, slides: Sequence[SlideWork]) -> list[SlideIssue]:
    """The name and handle a persona does not have, so the last slide lacks them."""
    closing = {
        record_index(record)
        for record in deck.records
        if record.get(_SLIDE_TYPE) == SLIDE_TYPE_CTA
    }
    return [
        SlideIssue(*_NOT_SIGNED[part], slide.index, blocking=False)
        for slide in slides
        if slide.index in closing
        for part in missing_signature(slide, deck.project)
    ]


def _in_points(
    slides: Sequence[SlideWork], languages: Sequence[str]
) -> tuple[SlideIssue, ...]:
    """The points and lines without a text in a language, and what is too long."""
    found = []
    for slide in slides:
        known = [path for own in slide.texts.values() for path in own]
        labels = label_paths(slide.lists or {}, known)
        found += [
            SlideIssue(CODE_POINT_EMPTY, _POINT_EMPTY, slide.index, language, path)
            for language, path in empty_points(slide, languages, labels)
        ]
        found += [
            SlideIssue(CODE_LINE_EMPTY, _LINE_EMPTY, slide.index, *place)
            for place in empty_closing_lines(slide, languages)
        ]
        found += [
            SlideIssue(CODE_SOURCE_EMPTY, _SOURCE_EMPTY, slide.index, *place)
            for place in empty_source_lines(slide, languages)
        ]
        found += [
            SlideIssue(CODE_SOURCE_TOO_LONG, _SOURCE_TOO_LONG, slide.index, *place)
            for place in long_source_lines(slide, languages)
        ]
        found += [
            SlideIssue(CODE_LABEL_TOO_LONG, _LABEL_TOO_LONG, slide.index, *place)
            for place in too_long(slide, languages)
        ]
    return tuple(found)


def _not_drawn(deck: EditorDeck, slides: Sequence[SlideWork]) -> list[SlideIssue]:
    """The lists that got more points than a slide draws; the others stay as made."""
    own = {slide.index: slide.lists or {} for slide in deck.current.slides}
    return [
        SlideIssue(CODE_TOO_MANY_POINTS, _TOO_MANY_POINTS, slide.index, None, name)
        for slide in slides
        for name, icons in (slide.lists or {}).items()
        if name != ADDED_KEY
        and len(icons) > max(DRAWN_POINTS, len(own.get(slide.index, {}).get(name, ())))
    ]


def _about_english(issue: SlideValidationViolation) -> bool:
    return issue.locale == LANGUAGE_EN or issue.code in _ABOUT_BOTH_LANGUAGES


def refuse_held(
    deck: EditorDeck, slides: Sequence[SlideWork], approving: Collection[int]
) -> None:
    """Refuse to approve a slide a blocking check holds.

    The slides of finished files passed when they were made: one approved again with the
    same content is not judged by rules that changed since.
    """
    same = {
        own.index
        for own, slide in zip(deck.current.slides, slides, strict=True)
        if deck.finished and slide.same_content(own)
    }
    held = [
        issue
        for issue in slide_issues(deck, slides)
        if issue.blocking and issue.slide_index in set(approving) - same
    ]
    if held:
        raise SlidesHeldError(held)


def refuse_unfinished(deck: EditorDeck, slides: Sequence[SlideWork]) -> None:
    """Refuse to finish while a check holds the deck.

    What already held a finished carousel before the edit does not hold it again.
    """
    known = set(slide_issues(deck, deck.current.slides)) if deck.finished else set()
    held = [
        issue
        for issue in slide_issues(deck, slides)
        if issue.blocking and issue not in known
    ]
    if held:
        raise SlidesHeldError(held)


def text_limits(deck: EditorDeck) -> dict[int, SlideLimits]:
    """The length limits of each slide's texts, by language and path."""
    found: dict[int, SlideLimits] = {}
    for record, work in zip(deck.records, deck.current.slides, strict=True):
        slide_type, index = str(record.get(_SLIDE_TYPE) or ""), record_index(record)
        found[index] = {}
        for language, texts in work.texts.items():
            payload = as_dict(record.get(PAYLOAD_KEYS[language])) or {}
            scope = LimitScope(slide_type, role_at(deck.policy, index), language)
            typed = {**payload, _SLIDE_TYPE: slide_type}
            room = dict.fromkeys(work.lists or {}, ("",) * MAX_LIST_POINTS)
            limits = {
                path: field_limit(typed, path, (scope, deck.policy))
                for path in dict.fromkeys((*texts, *list_paths(room)))
                if not is_label(path)
            }
            limits |= {
                path: FieldLimit(path, LABEL_MAX_CHARS)
                for path in label_paths(room, texts)
            }
            if SOURCE_LINE_KEY in texts:
                limits[SOURCE_LINE_KEY] = FieldLimit(
                    SOURCE_LINE_KEY, CITATION_LABEL_MAX_CHARS
                )
            found[index][language] = {
                path: limit for path, limit in limits.items() if limit is not None
            }
    return found


__all__ = [
    "SlideLimits",
    "refuse_held",
    "refuse_unfinished",
    "slide_issues",
    "text_limits",
]
