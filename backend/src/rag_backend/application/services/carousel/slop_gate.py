"""The generic wording of a carousel's slides, when its profile blocks it.

The profile's choice and its banned phrases are frozen in the state when the carousel
starts, next to the claim rules. Each finding names the field, so the repair loop can
rewrite it; a handwritten label has no field, because nothing rewrites labels.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
)
from rag_backend.domain.constants import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CTA,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_presentation import (
    SEVERITY_BLOCKER,
    SEVERITY_WARNING,
)
from rag_backend.domain.constants.slop_rules import (
    COPY_FIXES,
    SLOP_CLICHE,
    SLOP_GENERIC_HEADING,
    SLOP_OFF_TOPIC_HEADING,
)
from rag_backend.domain.constants.workflow_state_fields import (
    CLAIM_RULES_FORBIDDEN,
    CLAIM_RULES_SLOP,
    STATE_FIELD_CLAIM_RULES,
    STATE_FIELD_SLIDE_INDEX,
    STATE_FIELD_SLIDE_TYPE,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.domain.slide_objects import VISUAL_KEY, label_texts
from rag_backend.domain.slop_copy import (
    SlopFinding,
    is_off_topic,
    is_stock_heading,
    slop_in_text,
    subject_stems,
)

_HEADING = "heading"
_MESSAGE = 'Generic: "{excerpt}". {fix}'
_LOCALES = ((LANGUAGE_PT, PRESENTATION_PT_KEY), (LANGUAGE_EN, PRESENTATION_EN_KEY))
_FIXED_HEADINGS = frozenset({SLIDE_TYPE_CLOSING, SLIDE_TYPE_CTA, SLIDE_TYPE_SUMMARY})


def frozen_rules(state: Mapping[str, object]) -> dict[str, object]:
    """What the carousel's profile decided about its copy when it started."""
    return as_dict(state.get(STATE_FIELD_CLAIM_RULES)) or {}


def forbidden_phrases(state: Mapping[str, object]) -> list[str]:
    """The phrases the profile bans."""
    raw = frozen_rules(state).get(CLAIM_RULES_FORBIDDEN)
    return [str(each) for each in raw] if isinstance(raw, list) else []


def blocks_slop(state: Mapping[str, object]) -> bool:
    """Whether the carousel's profile has the slop gate on."""
    return frozen_rules(state).get(CLAIM_RULES_SLOP) is True


def _heading(slide: Mapping[str, object], key: str) -> str:
    return text_at(as_dict(slide.get(key)) or {}, _HEADING)


def _subject(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> frozenset[str]:
    """The words of the topic, the brief and the sources, and of the opening.

    A later heading may pick up a word of the first one, which names the subject itself.
    """
    brief = as_dict(state.get("brief")) or {}
    sources = brief.get("sources")
    texts = [each for each in brief.values() if isinstance(each, str)]
    for source in sources if isinstance(sources, list) else []:
        texts.extend(str(each) for each in (as_dict(source) or {}).values())
    given = subject_stems(texts)
    opening = _heading(slides[0], PRESENTATION_PT_KEY) if slides else ""
    if is_off_topic(opening, given):
        return given
    return given | subject_stems([opening]) if given else given


def _in_fields(
    slide: Mapping[str, object], cliches: Sequence[str]
) -> Iterator[tuple[str, str | None, SlopFinding]]:
    """Every (locale, field, finding) of the slide's words."""
    for locale, key in _LOCALES:
        payload = as_dict(slide.get(key)) or {}
        for path in visible_paths(payload):
            for finding in slop_in_text(text_at(payload, path), cliches):
                yield locale, path, finding
        for label in label_texts(slide.get(VISUAL_KEY), locale):
            for finding in slop_in_text(label, cliches):
                yield locale, None, finding


def _in_heading(
    slide: Mapping[str, object], subject: frozenset[str]
) -> Iterator[tuple[str, str | None, SlopFinding]]:
    """A known empty heading, or a Portuguese one without a word of the subject."""
    if slide.get(STATE_FIELD_SLIDE_TYPE) in _FIXED_HEADINGS:
        return
    headings = {locale: _heading(slide, key) for locale, key in _LOCALES}
    empty = [each for each in headings if is_stock_heading(headings[each])]
    for locale in empty:
        yield locale, _HEADING, SlopFinding(SLOP_GENERIC_HEADING, headings[locale])
    portuguese = headings[LANGUAGE_PT]
    if LANGUAGE_PT not in empty and is_off_topic(portuguese, subject):
        yield LANGUAGE_PT, _HEADING, SlopFinding(SLOP_OFF_TOPIC_HEADING, portuguese)


def _violation(
    finding: SlopFinding, slide_index: int | None, place: tuple[str | None, str | None]
) -> SlideValidationViolation:
    return SlideValidationViolation(
        code=finding.code,
        message=_MESSAGE.format(excerpt=finding.excerpt, fix=COPY_FIXES[finding.code]),
        slide_index=slide_index,
        locale=place[0],
        field=place[1],
        severity=(
            SEVERITY_WARNING
            if finding.code == SLOP_OFF_TOPIC_HEADING
            else SEVERITY_BLOCKER
        ),
    )


def slop_in_posts(
    state: Mapping[str, object], fields: Sequence[str]
) -> list[SlideValidationViolation]:
    """The profile's banned phrases in the caption and the posts."""
    if not blocks_slop(state):
        return []
    cliches = forbidden_phrases(state)
    return [
        _violation(finding, None, (None, field))
        for field in fields
        for finding in slop_in_text(str(state.get(field) or ""), cliches)
        if finding.code == SLOP_CLICHE
    ]


def slop_violations(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """The generic wording of ``slides``; none when the profile has the gate off."""
    if not blocks_slop(state):
        return []
    cliches, subject = forbidden_phrases(state), _subject(state, slides)
    violations: list[SlideValidationViolation] = []
    for slide in slides:
        index = slide.get(STATE_FIELD_SLIDE_INDEX)
        found = [*_in_fields(slide, cliches), *_in_heading(slide, subject)]
        violations.extend(
            _violation(
                finding, index if isinstance(index, int) else None, (locale, field)
            )
            for locale, field, finding in dict.fromkeys(found)
        )
    return violations


def slop_blockers(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """The generic wording that stops an approval; a warning does not."""
    return [each for each in slop_violations(state, slides) if each.is_blocker]


__all__ = [
    "blocks_slop",
    "forbidden_phrases",
    "frozen_rules",
    "slop_blockers",
    "slop_in_posts",
    "slop_violations",
]
