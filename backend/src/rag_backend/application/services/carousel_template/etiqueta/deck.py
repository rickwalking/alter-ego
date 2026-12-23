"""The whole ``etiqueta`` page: one ground, one composition and one footer per slide."""

from __future__ import annotations

import html
from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.etiqueta import (
    compositions,
    library,
)
from rag_backend.application.services.carousel_template.etiqueta.styles import (
    GRAIN,
    SHARED_FILTERS,
    stylesheet,
)
from rag_backend.application.services.carousel_template.identity import slide_identity
from rag_backend.domain.citations import CITATION_KEY, CITATION_LABEL, clean_citation
from rag_backend.domain.constants import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CTA,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.carousel_cta import CTA_GOAL_SEND, DEFAULT_CTA_GOAL
from rag_backend.domain.constants.presentation_roles import ROLE_SAVE
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.slide_objects import VISUAL_KEY
from rag_backend.modules.business_profile import BusinessProfile, carousel_profile

_OBJECT, _OBJECT_BELOW, _TAGS, _CHECKLIST, _CTA = (
    "object",
    "object_below",
    "tags",
    "checklist",
    "cta",
)
_COMPOSITION_GROUNDS = {
    _TAGS: (library.LOUCA, library.CEU, library.GOIABA),
    _CHECKLIST: (library.CEU, library.GOIABA, library.LOUCA),
    _CTA: (library.MATA,),
}
_REPEATED_GROUND = 100
_SAME_IN_A_ROW = 2
_SEND_TO = (("quem precisa", "ver isto"), ("who needs", "to see this"))
_COUNTER = {True: "{} of {}", False: "{} de {}"}


@dataclass(frozen=True)
class _Plan:
    """What one slide shows, before it is drawn."""

    slide: SlideDict
    number: int
    role: str
    composition: str
    item: library.DrawnObject
    ground: str = ""


@dataclass(frozen=True)
class _Deck:
    """What every slide of the deck shares."""

    project: CarouselProject
    profile: BusinessProfile
    language: str
    total: int


def _roles(project: CarouselProject, total: int) -> dict[int, str]:
    """Slide number to role, from the project's contract sized to this deck."""
    try:
        policy = project_policy(replace(project, slide_count=total))
    except PresentationPolicyError:
        return {}
    return {slide.slide_number: slide.role or "" for slide in policy.slides}


def _composition(slide: SlideDict, role: str, previous: Sequence[_Plan]) -> str:
    """The slide's composition; a third one in a row takes another layout."""
    slide_type = slide["type"]
    if slide_type == SLIDE_TYPE_CTA:
        return _CTA
    has_points = bool(compositions.copy_of(slide).points)
    if has_points and (role == ROLE_SAVE or slide_type == SLIDE_TYPE_CLOSING):
        return _CHECKLIST
    recent = [plan.composition for plan in previous[-_SAME_IN_A_ROW:]]
    if has_points:
        return _CHECKLIST if recent == [_TAGS] * _SAME_IN_A_ROW else _TAGS
    return _OBJECT_BELOW if recent == [_OBJECT] * _SAME_IN_A_ROW else _OBJECT


def spread_grounds(choices: Sequence[tuple[str, ...]]) -> list[str]:
    """One ground per slide, unlike its neighbors, close to each first choice.

    ``choices`` are the grounds each slide reads on, best first.
    """
    paths: dict[str, tuple[int, list[str]]] = {"": (0, [])}
    for grounds in choices:
        paths = {
            ground: min(
                (
                    cost + place + (_REPEATED_GROUND if last == ground else 0),
                    [*path, ground],
                )
                for last, (cost, path) in paths.items()
            )
            for place, ground in enumerate(grounds)
        }
    return min(paths.values())[1]


def _plan(deck: _Deck, slides: Sequence[SlideDict]) -> list[_Plan]:
    """The slides in order, with their compositions, objects and grounds."""
    roles = _roles(deck.project, deck.total)
    plans: list[_Plan] = []
    for slide in slides:
        number = int(slide["number"])
        role = roles.get(number, "")
        composition = _composition(slide, role, plans)
        item = library.DrawnObject("")
        if composition in {_OBJECT, _OBJECT_BELOW}:
            request = library.ObjectRequest(role, number, deck.language)
            item = library.chosen_object(slide.get(VISUAL_KEY), request)
        plans.append(_Plan(slide, number, role, composition, item))
    grounds = spread_grounds([
        _COMPOSITION_GROUNDS.get(plan.composition)
        or library.OBJECT_GROUNDS[plan.item.key]
        for plan in plans
    ])
    return [
        replace(plan, ground=ground)
        for plan, ground in zip(plans, grounds, strict=True)
    ]


def _source_line(deck: _Deck, plan: _Plan) -> str:
    """The citation of the slide's rule, the disclaimer at the end, else the company."""
    citation = clean_citation(plan.slide.get(CITATION_KEY))
    if citation is not None:
        return citation[CITATION_LABEL]
    disclaimer = deck.profile.gates.footer_disclaimer
    if plan.composition == _CTA and disclaimer is not None:
        return disclaimer.en if deck.language == LANGUAGE_EN else disclaimer.pt
    return slide_identity(deck.project).name


def _default_labels(deck: _Deck) -> tuple[str, ...]:
    """Who to send it to, when the copy names nobody; "this person" needs one."""
    if (deck.project.cta_goal or DEFAULT_CTA_GOAL) != CTA_GOAL_SEND:
        return ()
    return _SEND_TO[deck.language == LANGUAGE_EN]


def _inner(deck: _Deck, plan: _Plan) -> str:
    copy = compositions.copy_of(plan.slide)
    labels = library.label_texts(plan.slide.get(VISUAL_KEY), deck.language)
    if plan.composition == _TAGS:
        written_for_points = library.requested_object(plan.slide.get(VISUAL_KEY))
        return compositions.tags_slide(
            copy, labels if written_for_points == _TAGS else ()
        )
    if plan.composition == _CHECKLIST:
        return compositions.checklist_slide(copy)
    if plan.composition == _CTA:
        identity = slide_identity(deck.project)
        return compositions.cta_slide(
            compositions.SignOff(
                sentence=identity.cta_sentence(deck.project.cta_goal, deck.language),
                identity=identity,
                labels=labels or _default_labels(deck),
                language=deck.language,
            )
        )
    return compositions.object_slide(
        copy, plan.item, (deck.language, plan.composition == _OBJECT_BELOW)
    )


def _slide_html(deck: _Deck, plan: _Plan) -> str:
    source = html.escape(_source_line(deck, plan))
    counter = _COUNTER[deck.language == LANGUAGE_EN].format(plan.number, deck.total)
    return (
        f'<section class="slide on-{plan.ground}" data-etiqueta-slide="{plan.number}" '
        f'data-composition="{plan.composition}" data-object="{plan.item.key}">'
        f"{_inner(deck, plan)}"
        f'<div class="foot" data-foot><span>{source}</span>'
        f"<span>{counter}</span></div>{GRAIN}</section>"
    )


def render_etiqueta_deck(
    project: CarouselProject, slides: Sequence[SlideDict], language: str
) -> str:
    """The self-contained page of a carousel whose profile selects this template."""
    profile = carousel_profile(project)
    deck = _Deck(project, profile, language, len(slides))
    sections = "\n".join(_slide_html(deck, plan) for plan in _plan(deck, slides))
    colors = {**profile.visual.palette, **profile.visual.shades}
    return (
        f'<!DOCTYPE html>\n<html lang="{html.escape(language)}">\n<head>\n'
        '<meta charset="UTF-8">\n'
        f"<title>{html.escape(project.title or project.topic)}</title>\n"
        f"<style>\n{stylesheet(colors)}</style>\n</head>\n<body>\n{SHARED_FILTERS}\n"
        f"{sections}\n</body>\n</html>"
    )


__all__ = ["render_etiqueta_deck"]
