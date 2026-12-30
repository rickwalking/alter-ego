"""Ask for the points a list still needs, when the outline cannot give them.

A summary or closing slide with too few points holds the whole carousel. The repair
can only rewrite a text that is there, so a list gets empty points up to the number the
contract wants, and each empty text is asked for with what the carousel says. A point
nobody wrote is taken out again.

Pure: no DB, no LLM.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    items_of,
    text_at,
)
from rag_backend.application.services.carousel.presentation_content_rules import (
    complete_item_count,
    rule_active,
    slide_type_of,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    CarouselPresentationPolicy,
)
from rag_backend.application.services.carousel.structure_fill import SlideOutline
from rag_backend.domain.constants.carousel import (
    LANGUAGE_PT,
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.carousel_presentation import (
    MIN_CLOSING_ACTIONS,
    MIN_SUMMARY_POINTS,
    VIOLATION_CLOSING_ACTIONS_MISSING,
    VIOLATION_SUMMARY_POINTS_MISSING,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation

_TEXTS = ("title", "body")
_ICON = "icon_name"
_SAID_CHARS = 220
_ASK = (
    "This text is empty: write the {text} of point {number} of this slide's list. "
    "{purpose} The title is a few words, the body one full sentence that goes with it. "
    "Take it only from what the carousel says, and do not repeat another point. "
    "Points there already: {there}. {planned}The carousel says: {said}"
)
_PLANNED = "The points planned for this slide: {points}. "
_NONE = "none"


@dataclass(frozen=True)
class _Wanted:
    """The list a kind of slide needs, how many points, and what they are for."""

    code: str
    name: str
    least: int
    purpose: str
    counted: tuple[str, ...]


_LISTS = {
    SLIDE_TYPE_CLOSING: _Wanted(
        VIOLATION_CLOSING_ACTIONS_MISSING,
        "actions",
        MIN_CLOSING_ACTIONS,
        "Each point is one step the reader can take now.",
        ("actions", "features"),
    ),
    SLIDE_TYPE_SUMMARY: _Wanted(
        VIOLATION_SUMMARY_POINTS_MISSING,
        "summary_points",
        MIN_SUMMARY_POINTS,
        "Each point is one thing worth remembering.",
        ("summary_points",),
    ),
}


def _short_of(
    payload: Mapping[str, object], policy: CarouselPresentationPolicy
) -> _Wanted | None:
    """The list of the slide that has too few points; None when nothing is missing."""
    kind = slide_type_of(payload)
    wanted = _LISTS.get(kind)
    if wanted is None or not rule_active(policy, wanted.code, kind):
        return None
    enough = complete_item_count(payload, *wanted.counted) >= wanted.least
    return None if enough else wanted


def _is_empty(item: Mapping[str, object]) -> bool:
    return not any(str(item.get(text) or "").strip() for text in _TEXTS)


def with_empty_points(
    slide: Mapping[str, object], policy: CarouselPresentationPolicy
) -> dict[str, object]:
    """The slide with as many Portuguese points as its list needs, new ones empty."""
    payload = as_dict(slide.get(PRESENTATION_PT_KEY)) or {}
    wanted = _short_of(payload, policy)
    if wanted is None:
        return dict(slide)
    icons = policy.lucide_icon_allowlist
    points = [dict(item) for item in items_of(payload, wanted.name)]
    elsewhere = complete_item_count(
        payload, *(name for name in wanted.counted if name != wanted.name)
    )
    for at in range(len(points), wanted.least - elsewhere):
        icon = {_ICON: icons[at % len(icons)]} if icons else {}
        points.append({**icon, **dict.fromkeys(_TEXTS, "")})
    return {**slide, PRESENTATION_PT_KEY: {**payload, wanted.name: points}}


def _written(
    slide: Mapping[str, object], before: Mapping[str, object]
) -> dict[str, object]:
    """The slide without the points nobody wrote."""
    payload = as_dict(slide.get(PRESENTATION_PT_KEY)) or {}
    wanted = _LISTS.get(slide_type_of(payload))
    points = items_of(payload, wanted.name) if wanted else []
    if wanted is None or not any(_is_empty(item) for item in points):
        return dict(slide)
    kept = [item for item in points if not _is_empty(item)]
    updated = {**payload, wanted.name: kept}
    had = as_dict(before.get(PRESENTATION_PT_KEY)) or {}
    if not kept and wanted.name not in had:
        del updated[wanted.name]
    return {**slide, PRESENTATION_PT_KEY: updated}


def without_empty_points(
    slides: Sequence[Mapping[str, object]], original: Sequence[Mapping[str, object]]
) -> list[dict[str, object]]:
    """The slides without the points nobody wrote; a list never had stays away."""
    before = {slide.get(STATE_FIELD_SLIDE_INDEX): slide for slide in original}
    return [
        _written(slide, before.get(slide.get(STATE_FIELD_SLIDE_INDEX), {}))
        for slide in slides
    ]


def _said(slides: Sequence[Mapping[str, object]]) -> str:
    """What each slide says in Portuguese, in short."""
    lines = []
    for slide in slides:
        payload = as_dict(slide.get(PRESENTATION_PT_KEY)) or {}
        points = [
            text_at(item, text)
            for name in ("features", "summary_points")
            for item in items_of(payload, name)
            for text in _TEXTS
        ]
        texts = (text_at(payload, "heading"), text_at(payload, "body"), *points)
        words = " ".join(" ".join(text.split()) for text in texts if text.strip())
        if words:
            lines.append(f"[{slide.get(STATE_FIELD_SLIDE_INDEX)}] {_cut(words)}")
    return " ".join(lines)


def _cut(words: str) -> str:
    if len(words) <= _SAID_CHARS:
        return words
    return words[: _SAID_CHARS + 1].rsplit(" ", 1)[0]


def _planned(entry: SlideOutline | None) -> str:
    points = [" ".join(point.split()) for point in entry.key_points] if entry else []
    return _PLANNED.format(points="; ".join(points)) if points else ""


def missing_point_requests(
    slides: Sequence[Mapping[str, object]],
    policy: CarouselPresentationPolicy,
    outline: Mapping[int, SlideOutline],
) -> list[SlideValidationViolation]:
    """One request for every empty text of a list that has too few points.

    The key points ``outline`` has for the slide go with it: they are what to say.
    """
    found: list[SlideValidationViolation] = []
    for slide in slides:
        payload = as_dict(slide.get(PRESENTATION_PT_KEY)) or {}
        index = slide.get(STATE_FIELD_SLIDE_INDEX)
        wanted = _short_of(payload, policy)
        if wanted is None or not isinstance(index, int):
            continue
        points = items_of(payload, wanted.name)
        titles = [str(item.get(_TEXTS[0]) or "").strip() for item in points]
        planned = _planned(outline.get(index))
        there = "; ".join(title for title in titles if title) or _NONE
        found += [
            SlideValidationViolation(
                code=wanted.code,
                message=_ASK.format(
                    text=text,
                    number=at + 1,
                    purpose=wanted.purpose,
                    there=there,
                    planned=planned,
                    said=_said(slides),
                ),
                slide_index=index,
                locale=LANGUAGE_PT,
                field=f"{wanted.name}[{at}].{text}",
            )
            for at, item in enumerate(points)
            for text in _TEXTS
            if not str(item.get(text) or "").strip()
        ]
    return found


__all__ = ["missing_point_requests", "with_empty_points", "without_empty_points"]
