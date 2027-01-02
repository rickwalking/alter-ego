"""Deterministic presentation copy repair for one bounded attempt per locale.

The sentence-case repair skips over HTML tags so it uppercases the first visible letter,
not a character inside a tag name. A body over its budget keeps the whole sentences that
fit. No text is ever cut inside a sentence: without one that fits, a cover goes without
its small text where its contract allows that, and any other slide stays as it is.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Set
from typing import TypedDict

from rag_backend.application.services.carousel.emphasis_leftovers import (
    drop_leftover_emphasis,
)
from rag_backend.application.services.carousel.owner_autofix_paths import map_texts
from rag_backend.application.services.carousel.owner_autofix_text import (
    normalize_emphasis,
)
from rag_backend.application.services.carousel.presentation_content_rules import (
    may_lack_body,
)
from rag_backend.application.services.carousel.presentation_policy import (
    CarouselPresentationPolicy,
)
from rag_backend.application.services.carousel.presentation_validation_fields import (
    body_budget_for_slide_type,
)
from rag_backend.application.services.carousel.sentence_case import (
    opens_with_allowlisted,
)
from rag_backend.application.services.carousel.slide_scaffold_recovery import (
    recover_scaffold_body,
    strip_scaffold_labels,
)
from rag_backend.application.services.carousel.whole_sentences import (
    whole_sentences_within,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.carousel_presentation import (
    VIOLATION_BODY_TOO_LONG,
    VIOLATION_DASH_PUNCTUATION_FORBIDDEN,
    VIOLATION_DRAFTING_SCAFFOLD_PRESENT,
    VIOLATION_EMPHASIS_MARKUP_LOCALE_MISMATCH,
    VIOLATION_HEADING_NOT_SENTENCE_CASE_EN,
    VIOLATION_HEADING_REPEATED_IN_BODY,
    VIOLATION_VISIBLE_EMOJI_FORBIDDEN,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation


class RepairFieldCommand(TypedDict):
    """Parameters for repairing a single text field."""

    payload: dict[str, object]
    field: str
    violations: Set[str]
    locale: str


_EM_DASH = "\u2014"
_EN_DASH = "\u2013"
_EMOJI_PATTERN = re.compile(
    r"[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F600-\U0001F64F]",
    flags=re.UNICODE,
)


def _strip_visible_emoji(text: str) -> str:
    return _EMOJI_PATTERN.sub("", text).strip()


def _replace_forbidden_dashes(text: str) -> str:
    return text.replace(_EM_DASH, "-").replace(_EN_DASH, "-")


_HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
_HEADING_CASE_FIELDS = frozenset({None, "heading"})


def repair_text_sentence_case_en(text: str, allowlist: Iterable[str] = ()) -> str:
    """Uppercase the first visible letter of EN render-source copy.

    Skips leading HTML tags so headings/bodies wrapped in markup
    (e.g. ``<b>insight</b>``) are sentence-cased on the first visible
    letter rather than a character inside the tag. Idempotent: already
    sentence-cased text is returned unchanged, and so is text that opens with
    an allowlisted token.
    """
    if not text or opens_with_allowlisted(text, allowlist):
        return text
    index = 0
    length = len(text)
    while index < length:
        tag_match = _HTML_TAG_PATTERN.match(text, index)
        if tag_match is not None:
            index = tag_match.end()
            continue
        char = text[index]
        if char.isalpha():
            if char.islower():
                return text[:index] + char.upper() + text[index + 1 :]
            return text
        index += 1
    return text


def _slide_field_codes(
    violations: tuple[SlideValidationViolation, ...],
) -> set[str]:
    """Violation codes of the slide's own fields.

    An item title reports the heading case code too, and that says nothing about the
    slide heading: left in, it would make the heading repair rewrite a heading that
    passed the check, such as one that opens with an allowlisted token.
    """
    return {
        violation.code
        for violation in violations
        if violation.code != VIOLATION_HEADING_NOT_SENTENCE_CASE_EN
        or violation.field in _HEADING_CASE_FIELDS
    }


def _repair_text_field(
    command: RepairFieldCommand,
) -> None:
    payload = command["payload"]
    field = command["field"]
    violations = command["violations"]
    locale = command["locale"]
    raw = payload.get(field)
    if not isinstance(raw, str) or not raw:
        return
    repaired = raw
    if VIOLATION_VISIBLE_EMOJI_FORBIDDEN in violations:
        repaired = _strip_visible_emoji(repaired)
    if VIOLATION_DASH_PUNCTUATION_FORBIDDEN in violations:
        repaired = _replace_forbidden_dashes(repaired)
    if (
        field == "heading"
        and locale == LANGUAGE_EN
        and VIOLATION_HEADING_NOT_SENTENCE_CASE_EN in violations
    ):
        repaired = repair_text_sentence_case_en(repaired)
    payload[field] = repaired


_HEADING_TAIL_WORDS = 3
_HEADING_TAIL_MARKS = (",", ".", "!", "?", "…")


def _plain(text: str) -> str:
    return re.sub(r"<[^>]+>|[*_`]", "", text).strip()


def _is_heading_tail(rest: str) -> bool:
    """Whether ``rest`` only ends the heading: nothing, or ", gente"."""
    words = re.findall(r"\w+", rest)
    ends = not words or rest.lstrip().startswith(_HEADING_TAIL_MARKS)
    return ends and len(words) <= _HEADING_TAIL_WORDS


def _line_without(line: str, needles: set[str]) -> str:
    """``line`` without the repeated heading; "" when it says nothing else.

    The heading in bold with one word more is still the heading: taking only its
    words out would leave the marks and that word on the slide.
    """
    cleaned = line
    for needle in needles:
        cleaned = re.compile(re.escape(needle), re.IGNORECASE).sub(" ", cleaned)
    if cleaned == line:
        return line
    if _is_heading_tail(_plain(cleaned)):
        return ""
    cleaned = drop_leftover_emphasis(cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip(" \t\n.,:;-")


def _strip_heading_from_body(body: str, heading: str) -> str:
    """Remove the heading text repeated inside the body (case-insensitive).

    Strips both the raw heading and a markup-free variant, and tidies the lines that
    had it; the other lines stay as written.
    """
    needles = {needle for needle in (heading.strip(), _plain(heading)) if needle}
    lines = [_line_without(line, needles) for line in body.splitlines()]
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return cleaned or body


def _repair_scaffold_fields(
    payload: dict[str, object],
    codes: Set[str],
    locale: str,
) -> None:
    """Strip drafting-scaffold labels from visible copy.

    Item titles and bodies, and the TL;DR, are visible copy too.
    """
    if VIOLATION_DRAFTING_SCAFFOLD_PRESENT not in codes:
        return
    body = payload.get("body")
    if isinstance(body, str) and body:
        payload["body"] = recover_scaffold_body(body, locale)
    heading = payload.get("heading")
    if isinstance(heading, str) and heading:
        payload["heading"] = strip_scaffold_labels(heading) or heading
    payload.update(map_texts(payload, strip_scaffold_labels))


def _repair_emphasis_locale(
    payload: dict[str, object],
    codes: Set[str],
    locale: str,
) -> None:
    """Rewrite balanced emphasis into the locale's convention.

    The mismatch rule is a blocker, so the repair must fully clear it or the
    bounded repair discards the payload and the gate stays blocked (fail-closed).
    """
    if VIOLATION_EMPHASIS_MARKUP_LOCALE_MISMATCH not in codes:
        return
    payload.update(map_texts(payload, lambda text: normalize_emphasis(locale, text)))


def deterministic_repair_slide_payload(
    payload: Mapping[str, object],
    violations: tuple[SlideValidationViolation, ...],
    locale: str,
) -> dict[str, object]:
    """Apply deterministic markup/case/scaffold repairs for supported codes."""
    repaired = dict(payload)
    codes = _slide_field_codes(violations)
    _repair_scaffold_fields(repaired, codes, locale)
    _repair_emphasis_locale(repaired, codes, locale)
    _repair_text_field(
        RepairFieldCommand(
            payload=repaired, field="heading", violations=codes, locale=locale
        )
    )
    _repair_text_field(
        RepairFieldCommand(
            payload=repaired, field="body", violations=codes, locale=locale
        )
    )
    return repaired


def repair_body_length_and_heading(
    payload: Mapping[str, object],
    violations: tuple[SlideValidationViolation, ...],
    policy: CarouselPresentationPolicy,
) -> dict[str, object]:
    """Strip a repeated heading, then keep the sentences of a long body that fit.

    Needs the policy because the per-slide-type body budget lives on it. Returns
    the payload unchanged when there is no body or no length/heading violation. A long
    body without a sentence that fits is left out of a cover, and kept elsewhere.
    """
    repaired = dict(payload)
    body = repaired.get("body")
    if not isinstance(body, str) or not body:
        return repaired
    codes = {violation.code for violation in violations}
    if VIOLATION_HEADING_REPEATED_IN_BODY in codes:
        heading = repaired.get("heading")
        if isinstance(heading, str) and heading.strip():
            body = _strip_heading_from_body(body, heading)
    if VIOLATION_BODY_TOO_LONG in codes:
        slide_type = str(repaired.get("slide_type") or repaired.get("type") or "")
        budget = body_budget_for_slide_type(slide_type, policy)
        if budget is not None:
            kept = whole_sentences_within(body, budget.max_characters)
            if kept or may_lack_body(policy, slide_type):
                body = kept
    repaired["body"] = body
    return repaired


__all__ = [
    "deterministic_repair_slide_payload",
    "repair_body_length_and_heading",
    "repair_text_sentence_case_en",
]
