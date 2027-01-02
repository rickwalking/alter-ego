"""The whole ``etiqueta`` page: one ground, one composition and one footer per slide."""

from __future__ import annotations

import html
from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.added_parts import added_markup
from rag_backend.application.services.carousel_template.etiqueta import (
    compositions,
    library,
    photo,
)
from rag_backend.application.services.carousel_template.etiqueta.label import (
    send_field,
)
from rag_backend.application.services.carousel_template.etiqueta.styles import (
    GRAIN,
    SHARED_FILTERS,
    stylesheet,
)
from rag_backend.application.services.carousel_template.identity import (
    closing_line,
    slide_identity,
)
from rag_backend.application.services.carousel_template.item_colors import item_colors
from rag_backend.application.services.carousel_template.moved_parts import (
    colored_style,
    drawn_look,
    moved_style,
    paper_moves,
)
from rag_backend.application.services.carousel_template.slide_colors import (
    PAPER_RULES,
    paper_attributes,
)
from rag_backend.domain.citations import CITATION_KEY, CITATION_LABEL, clean_citation
from rag_backend.domain.constants import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CTA,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.carousel_cta import CTA_GOAL_SEND, DEFAULT_CTA_GOAL
from rag_backend.domain.constants.presentation_roles import CHECKLIST_ROLES
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.slide_additions import ADDED_KEY, added_words
from rag_backend.domain.slide_objects import LABELLED_POINTS, VISUAL_KEY
from rag_backend.modules.business_profile import BusinessProfile, carousel_profile

_OBJECT, _OBJECT_BELOW, _TAGS, _CHECKLIST, _CTA = (
    "object",
    "object_below",
    "tags",
    "checklist",
    "cta",
)
_WITH_OBJECT = frozenset({_OBJECT, _OBJECT_BELOW})
_COMPOSITION_GROUNDS = {
    _TAGS: (library.LOUCA, library.CEU, library.GOIABA),
    _CHECKLIST: (library.CEU, library.GOIABA, library.LOUCA),
    _CTA: (library.MATA,),
}
_REPEATED_GROUND = 100
_SAME_IN_A_ROW = 2
_SEND_TO = (("quem precisa", "ver isto"), ("who needs", "to see this"))
_NO_OBJECT = library.DrawnObject("")
_COUNTER = {True: "{} of {}", False: "{} de {}"}


@dataclass(frozen=True)
class _Plan:
    """What one slide shows, before it is drawn."""

    slide: SlideDict
    number: int
    role: str
    composition: str
    item: library.DrawnObject = _NO_OBJECT
    ground: str = ""


@dataclass(frozen=True)
class _Deck:
    """What every slide of the deck shares."""

    project: CarouselProject
    profile: BusinessProfile
    language: str
    total: int

    @property
    def is_first_edition(self) -> bool:
        """Whether the carousel keeps the look from before the designs changed."""
        return self.profile.visual.edition is None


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
    if has_points and (role in CHECKLIST_ROLES or slide_type == SLIDE_TYPE_CLOSING):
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


def _composed(deck: _Deck, slides: Sequence[SlideDict]) -> list[_Plan]:
    """The slides in order, each with its composition."""
    roles = _roles(deck.project, deck.total)
    plans: list[_Plan] = []
    for slide in slides:
        number = int(slide["number"])
        role = roles.get(number, "")
        plans.append(_Plan(slide, number, role, _composition(slide, role, plans)))
    return plans


def _with_object(deck: _Deck, plan: _Plan) -> _Plan:
    """The plan with the object its composition draws, if it draws one."""
    if plan.composition not in _WITH_OBJECT:
        return plan
    request = library.ObjectRequest(plan.role, plan.number, deck.language)
    item = library.chosen_object(plan.slide.get(VISUAL_KEY), request)
    return replace(plan, item=replace(item, keeps_blank=deck.is_first_edition))


def _plan(deck: _Deck, slides: Sequence[SlideDict]) -> list[_Plan]:
    """The slides in order, with their compositions, objects and grounds."""
    plans = [_with_object(deck, plan) for plan in _composed(deck, slides)]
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


def _takes_picture(deck: _Deck, plan: _Plan) -> bool:
    """Whether a generated picture belongs in the place of the slide's object."""
    if deck.profile.visual.pictures is None or plan.composition not in _WITH_OBJECT:
        return False
    numbers = artwork_slide_numbers(replace(deck.project, slide_count=deck.total))
    return numbers is None or plan.number in numbers


def _photo(deck: _Deck, plan: _Plan) -> photo.PrintedPhoto | None:
    """What is printed in the place of the object: a chosen photo first."""
    if plan.composition not in _WITH_OBJECT:
        return None
    chosen = photo.slide_photo(plan.slide, plan.number, deck.language)
    if chosen is not None or not _takes_picture(deck, plan):
        return chosen
    return photo.generated_photo(deck.project, plan.slide, plan.number)


def _labels(deck: _Deck, plan: _Plan) -> tuple[str, ...]:
    """The handwritten texts the slide's composition draws."""
    slide, composition = plan.slide, plan.composition
    visual = slide.get(VISUAL_KEY)
    if composition == _CHECKLIST:
        return ()
    if composition in _WITH_OBJECT:
        hidden = _photo(deck, plan) is not None
        return () if hidden else library.object_labels(visual, deck.language)
    labels = library.label_texts(visual, deck.language)
    if composition == _CTA:
        return labels[: compositions.SIGN_OFF_LINES] or _default_labels(deck)
    if library.requested_object(visual) != LABELLED_POINTS:
        return ()
    drawn = labels[: len(compositions.copy_of(slide).points)]
    return drawn if any(drawn) else ()


def _inner(deck: _Deck, plan: _Plan, shown: photo.PrintedPhoto | None) -> str:
    copy = compositions.copy_of(plan.slide)
    labels = _labels(deck, plan)
    if plan.composition == _TAGS:
        return compositions.tags_slide(copy, labels)
    if plan.composition == _CHECKLIST:
        return compositions.checklist_slide(copy)
    if plan.composition == _CTA:
        identity = slide_identity(deck.project)
        return compositions.cta_slide(
            compositions.SignOff(
                sentence=closing_line(plan.slide, deck.project, deck.language),
                identity=identity,
                labels=labels,
                field=send_field(labels, deck.language, repeats=deck.is_first_edition),
            )
        )
    on_top = plan.composition == _OBJECT_BELOW
    if shown is not None:
        return compositions.photo_slide(copy, shown, on_top=on_top)
    return compositions.object_slide(copy, plan.item, (deck.language, on_top))


def _slide_html(deck: _Deck, plan: _Plan) -> str:
    source = html.escape(_source_line(deck, plan))
    look, shown = drawn_look(plan.slide), _photo(deck, plan)
    mark = photo.picture_mark(plan.slide, shown) if _takes_picture(deck, plan) else ""
    name = f'[data-etiqueta-slide="{plan.number}"]'
    moves = paper_moves(name, look.moves if look else {})
    colored = item_colors(name, look.parts, on_paper=True) if look else ""
    counter = _COUNTER[deck.language == LANGUAGE_EN].format(plan.number, deck.total)
    return (
        f'<section class="slide on-{plan.ground}" data-etiqueta-slide="{plan.number}" '
        f'data-composition="{plan.composition}" data-object="{plan.item.key}"'
        f"{mark}{paper_attributes(look)}>"
        f"{colored_style(colored)}{photo.photo_style(name, look, shown)}"
        f"{moved_style(moves)}{_inner(deck, plan, shown)}"
        f"{added_markup(plan.slide, sized=True)}"
        f'<div class="foot" data-foot><span>{source}</span>'
        f"<span>{counter}</span></div>{GRAIN}</section>"
    )


def drawn_labels(
    project: CarouselProject, slides: Sequence[SlideDict], language: str
) -> dict[int, tuple[str, ...]]:
    """Slide number to the handwritten texts its drawing shows."""
    deck = _Deck(project, carousel_profile(project), language, len(slides))
    return {plan.number: _labels(deck, plan) for plan in _composed(deck, slides)}


@dataclass(frozen=True)
class DrawnText:
    """What a reader reads on one slide, and how many points it lists."""

    words: tuple[str, ...]
    points: int = 0


def _words(deck: _Deck, plan: _Plan) -> DrawnText:
    """The copy and labels of one slide; the last one draws its own sentence."""
    labels = _labels(deck, plan)
    added = added_words(plan.slide.get(ADDED_KEY))
    if plan.composition == _CTA:
        sentence = closing_line(plan.slide, deck.project, deck.language)
        return DrawnText((sentence, *labels, *added))
    copy = compositions.copy_of(plan.slide)
    points = (text for point in copy.points for text in point)
    texts = (copy.heading, copy.body, *points, *labels, *added)
    return DrawnText(tuple(text for text in texts if text), len(copy.points))


def drawn_words(
    project: CarouselProject, slides: Sequence[SlideDict], language: str
) -> dict[int, DrawnText]:
    """Slide number to the texts a reader sees on it, without the footer."""
    deck = _Deck(project, carousel_profile(project), language, len(slides))
    return {plan.number: _words(deck, plan) for plan in _composed(deck, slides)}


def render_etiqueta_deck(
    project: CarouselProject, slides: Sequence[SlideDict], language: str
) -> str:
    """The self-contained page of a carousel whose profile selects this template."""
    profile = carousel_profile(project)
    deck = _Deck(project, profile, language, len(slides))
    sections = "\n".join(_slide_html(deck, plan) for plan in _plan(deck, slides))
    colors = {**profile.visual.palette, **profile.visual.shades}
    extra = PAPER_RULES if "data-colored" in sections else ""
    extra += photo.PHOTO_RULES if 'class="print"' in sections else ""
    return (
        f'<!DOCTYPE html>\n<html lang="{html.escape(language)}">\n<head>\n'
        '<meta charset="UTF-8">\n'
        f"<title>{html.escape(project.title or project.topic)}</title>\n"
        f"<style>\n{stylesheet(colors)}{extra}</style>\n</head>\n<body>\n{SHARED_FILTERS}\n"
        f"{sections}\n</body>\n</html>"
    )


__all__ = ["DrawnText", "drawn_labels", "drawn_words", "render_etiqueta_deck"]
