"""Find what one language of a slide says and the other does not.

The contracts always declared ``translation_missing``, but nothing reported it: a body
the translator left empty passed as long as the slide had three points, and a point
title copied from Portuguese passed because only heading, body and TL;DR were compared.

- ``translation_missing`` (blocker): a text one language has and the other lacks.
- ``translation_not_english``: a point that is the Portuguese text pasted. It blocks
  when the words are Portuguese for sure; "Machine learning" may be right in both, so a
  text without that proof is a warning.
- ``wrong_language`` (blocker): a Portuguese text written in English, or the reverse.
- ``translation_differs`` (warning): other figures, a question asked once, or half of the
  text dropped. A person decides, since both texts can be fine.

Pure: no DB, no LLM. ``known`` are the findings the slide already has, so a gap is named
once. A closing line is left to the editor, the only place that writes one.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TypeAlias

from rag_backend.application.services.carousel.owner_autofix_paths import (
    items_of,
    text_at,
    visible_paths,
)
from rag_backend.application.services.carousel.presentation_content_rules import (
    TranslationCheckCommand,
)
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_autofix import (
    PORTUGUESE_ACCENTS,
    PORTUGUESE_MARKERS,
)
from rag_backend.domain.constants.carousel_presentation import (
    VIOLATION_ANNOUNCED_COUNT_FALSE,
    VIOLATION_PHRASE_NOT_TRANSLATED,
    VIOLATION_TRANSLATION_DIFFERS,
    VIOLATION_TRANSLATION_MISSING,
    VIOLATION_TRANSLATION_NOT_ENGLISH,
    VIOLATION_TRANSLATION_SHAPE_MISMATCH,
    VIOLATION_WRONG_LANGUAGE,
)
from rag_backend.domain.constants.language_parity import (
    GAP_MISSING_EN,
    GAP_MISSING_PT,
    GAP_QUOTE_CHARS,
    GAP_READS_ENGLISH,
    GAP_READS_PORTUGUESE,
    GAP_SAME,
)
from rag_backend.domain.language_parity import difference, is_copied, plain_text
from rag_backend.domain.models.carousel_presentation import (
    SlideValidationViolation,
    ViolationSeverity,
)
from rag_backend.domain.text_language import reads_as_english, reads_as_portuguese

_TLDR = "tldr_strip"
_ITEM_MARK = "["


def _paths(command: TranslationCheckCommand) -> list[str]:
    """The texts both languages have room for; a list of another length has none."""
    pt, en = command.pt_payload, command.en_payload
    shared = []
    for path in dict.fromkeys((*visible_paths(pt), *visible_paths(en))):
        name = path.split(_ITEM_MARK)[0]
        same_room = len(items_of(pt, name)) == len(items_of(en, name))
        if path != CLOSING_LINE_KEY and same_room:
            shared.append(path)
    return shared


def _is_portuguese(text: str) -> bool:
    """A Portuguese word or accent, which a copied English text would not have."""
    plain = plain_text(text).casefold()
    words = plain.replace(",", " ").replace(".", " ").split()
    return any(char in PORTUGUESE_ACCENTS for char in plain) or any(
        word in PORTUGUESE_MARKERS for word in words
    )


_Gap: TypeAlias = tuple[str, str, ViolationSeverity, str]
"""The code, the locale to write, the severity and what is wrong."""


def _missing(portuguese: str, english: str) -> _Gap | None:
    """The gap of a text only one language has."""
    if bool(portuguese) == bool(english):
        return None
    code = VIOLATION_TRANSLATION_MISSING
    if portuguese:
        return code, LANGUAGE_EN, "blocker", GAP_MISSING_EN
    said = GAP_MISSING_PT.format(text=english[:GAP_QUOTE_CHARS])
    return code, LANGUAGE_PT, "blocker", said


def _different(portuguese: str, english: str) -> _Gap | None:
    """The gap of two texts that do not say the same."""
    if is_copied(portuguese, english):
        severity: ViolationSeverity = (
            "blocker" if _is_portuguese(english) else "warning"
        )
        return VIOLATION_TRANSLATION_NOT_ENGLISH, LANGUAGE_EN, severity, GAP_SAME
    says = difference(portuguese, english)
    if not says:
        return None
    return VIOLATION_TRANSLATION_DIFFERS, LANGUAGE_EN, "warning", says


def _in_other_language(portuguese: str, english: str) -> _Gap | None:
    """The gap of a text written in the language of the other column."""
    code = VIOLATION_WRONG_LANGUAGE
    if reads_as_english(portuguese):
        said = GAP_READS_ENGLISH.format(text=english[:GAP_QUOTE_CHARS])
        return code, LANGUAGE_PT, "blocker", said
    if reads_as_portuguese(english):
        return code, LANGUAGE_EN, "blocker", GAP_READS_PORTUGUESE
    return None


def _found(command: TranslationCheckCommand, path: str) -> _Gap | None:
    portuguese = text_at(command.pt_payload, path).strip()
    english = text_at(command.en_payload, path).strip()
    misplaced = _in_other_language(portuguese, english)
    if misplaced is not None:
        return misplaced
    if not (portuguese and english):
        return _missing(portuguese, english)
    return _different(portuguese, english)


def _is_known(
    violation: SlideValidationViolation, known: Sequence[SlideValidationViolation]
) -> bool:
    places = {(each.locale, each.field) for each in known if each.is_blocker}
    shape_differs = any(
        each.code == VIOLATION_TRANSLATION_SHAPE_MISMATCH for each in known
    )
    return (violation.locale, violation.field) in places or (
        shape_differs and violation.field == _TLDR
    )


def parity_violations(
    command: TranslationCheckCommand, known: Sequence[SlideValidationViolation] = ()
) -> list[SlideValidationViolation]:
    """The gaps between the two languages of one slide, without the ``known`` ones."""
    if VIOLATION_TRANSLATION_MISSING not in command.policy.rule_severities:
        return []
    violations = []
    for path in _paths(command):
        found = _found(command, path)
        if found is None:
            continue
        code, locale, severity, message = found
        violation = SlideValidationViolation(
            code=code,
            message=message,
            slide_index=command.slide_index,
            locale=locale,
            field=path,
            severity=severity,
        )
        if not _is_known(violation, known):
            violations.append(violation)
    return violations


def doubtful_gaps(
    violations: Iterable[SlideValidationViolation], slides: frozenset[int]
) -> list[SlideValidationViolation]:
    """The gaps of ``slides`` that do not block, and so would never be asked for.

    A false number on the cover is settled by code before anything is asked.
    """
    codes = {
        VIOLATION_ANNOUNCED_COUNT_FALSE,
        VIOLATION_PHRASE_NOT_TRANSLATED,
        VIOLATION_TRANSLATION_DIFFERS,
        VIOLATION_TRANSLATION_NOT_ENGLISH,
    }
    return [
        each
        for each in violations
        if each.code in codes and not each.is_blocker and each.slide_index in slides
    ]


__all__ = ["doubtful_gaps", "parity_violations"]
