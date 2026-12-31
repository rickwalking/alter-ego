"""Read the stored slides of a carousel as the slides a design family draws."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import cast

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel.types import (
    MAX_FEATURE_ITEMS,
    SUBJECT_KEY,
    SlideDict,
)
from rag_backend.application.services.carousel_template.families.brand import (
    brand_of,
)
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    Picture,
    Point,
    Quote,
    SlideKind,
)
from rag_backend.application.services.carousel_template.identity import (
    closing_line,
    slide_identity,
)
from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.application.services.carousel_template.strategies.hook_face import (
    hook_photo_src,
)
from rag_backend.application.services.carousel_template.strategies.photo_errors import (
    slide_cover_src,
)
from rag_backend.domain.citations import CITATION_KEY, SOURCE_LINE_KEY, source_line
from rag_backend.domain.constants import (
    LANGUAGE_EN,
    SHARED_IMAGES_DIR_NAME,
    SLIDE_TYPE_CTA,
    SLIDE_TYPE_INTRO,
)
from rag_backend.domain.constants.news_quotes import (
    ATTRIBUTION_HANDLE_TEMPLATE,
    CARD_KEY_HANDLE,
    CARD_KEY_NAME,
    CARD_KEY_QUOTE,
)
from rag_backend.domain.constants.presentation_roles import ROLE_IMPACT, ROLE_POINT
from rag_backend.domain.content_mode import is_pov_family
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import VoiceMode, carousel_profile

_LISTS = ("summary_points", "features")
_BETWEEN = " · "
_ARGUED = frozenset({ROLE_IMPACT, ROLE_POINT, None})
"""The roles of the slides that are numbered; None is a contract without roles."""


@dataclass(frozen=True)
class _Deck:
    """What every slide of the deck shares."""

    project: CarouselProject
    language: str
    roles: Mapping[int, str | None]
    pictured: frozenset[int] | None


def _text(value: object) -> str:
    """A text on one line: a family chooses where the lines of a title break."""
    return " ".join(str(value or "").split())


def _items(value: object) -> list[Mapping[str, object]]:
    found = value if isinstance(value, list) else []
    return [each for each in found if isinstance(each, Mapping)][:MAX_FEATURE_ITEMS]


def _points(slide: SlideDict) -> tuple[Point, ...]:
    listed = next((each for name in _LISTS if (each := _items(slide.get(name)))), [])
    return tuple(
        Point(_text(each.get("title")), _text(each.get("body"))) for each in listed
    )


def _numbers(slide: SlideDict) -> tuple[Point, ...]:
    return tuple(
        Point(*(_text(each.get(key)) for key in ("value", "label", "detail")))
        for each in _items(slide.get("stats"))
    )


def _quote(slide: SlideDict) -> Quote | None:
    """The quoted words, exactly as they were said."""
    card = slide.get("insight")
    if not isinstance(card, Mapping) or not (words := _text(card.get(CARD_KEY_QUOTE))):
        return None
    handle = _text(card.get(CARD_KEY_HANDLE))
    author = _text(card.get(CARD_KEY_NAME)) or _text(card.get("attribution"))
    account = ATTRIBUTION_HANDLE_TEMPLATE.format(handle=handle) if handle else ""
    return Quote(words, ", ".join(each for each in (author, account) if each))


def _roles(project: CarouselProject, total: int) -> dict[int, str | None]:
    """Slide number to role, from the project's contract sized to this deck."""
    try:
        policy = project_policy(replace(project, slide_count=total))
    except PresentationPolicyError:
        return {}
    return {slide.slide_number: slide.role for slide in policy.slides}


def _cover_picture(project: CarouselProject, alt: str) -> Picture | None:
    """The chosen cover, or the owner's photo where slide 1 starts with one.

    A company never gets the owner's photo.
    """
    cover = project.slide_cover
    if cover is not None and (src := slide_cover_src(project)):
        return Picture(src, alt, cover.is_screenshot, cover.credit or "")
    if is_pov_family(project.content_mode) and brand_of(project) is None:
        return Picture(hook_photo_src(project), alt)
    return None


def _picture(deck: _Deck, slide: SlideDict) -> Picture | None:
    """The picture the slide shows; None where the contract makes none.

    A background a person chose needs its place all the same.
    """
    number, alt = int(slide["number"]), _text(slide.get("heading"))
    if slide["type"] == SLIDE_TYPE_CTA:
        return None
    if slide["type"] == SLIDE_TYPE_INTRO and (own := _cover_picture(deck.project, alt)):
        return own
    look = drawn_look(slide)
    has_own = look is not None and bool(look.hides_picture or look.picture_file)
    if not has_own and deck.pictured is not None and number not in deck.pictured:
        return None
    return Picture(f"{SHARED_IMAGES_DIR_NAME}/slide_{number}.jpg", alt)


def _notice(deck: _Deck, slide: SlideDict) -> str:
    """What a company's usual design says at the foot of its last slide."""
    if brand_of(deck.project) is None:
        return ""
    disclaimer = carousel_profile(deck.project).gates.footer_disclaimer
    own = ""
    if disclaimer is not None:
        own = disclaimer.en if deck.language == LANGUAGE_EN else disclaimer.pt
    said = (_text(source_line(slide.get(CITATION_KEY), deck.language)), _text(own))
    return _BETWEEN.join(each for each in said if each)


def _is_logo(project: CarouselProject) -> bool:
    """Whether what signs is the mark of a company, not the face of a person."""
    profile = carousel_profile(project)
    speaks_for_itself = profile.identity.voice_mode is VoiceMode.INSTITUTIONAL
    return speaks_for_itself and brand_of(project) is not None


def _closing(deck: _Deck, slide: SlideDict) -> FamilySlide:
    return FamilySlide(
        SlideKind.CLOSING,
        heading=_text(closing_line(slide, deck.project, deck.language)),
        identity=slide_identity(deck.project),
        language=deck.language,
        notice=_notice(deck, slide),
        is_logo=_is_logo(deck.project),
    )


def _slide(deck: _Deck, slide: SlideDict) -> FamilySlide:
    """The slide by what it holds; its place among the others is added later."""
    if slide["type"] == SLIDE_TYPE_CTA:
        return _closing(deck, slide)
    read = FamilySlide(
        SlideKind.TEXT,
        heading=_text(slide.get("heading")),
        body=_text(slide.get("body")),
        picture=_picture(deck, slide),
        language=deck.language,
        photo_only=deck.pictured == frozenset(),
        source=_text(cast(Mapping[str, object], slide).get(SOURCE_LINE_KEY)),
        identity=slide_identity(deck.project),
    )
    if slide["type"] == SLIDE_TYPE_INTRO:
        extra = _text(slide.get("tldr_strip"))
        return replace(read, kind=SlideKind.COVER, extra=extra)
    return _by_content(read, slide)


def _by_content(read: FamilySlide, slide: SlideDict) -> FamilySlide:
    """A slide between the first and the last, by the first thing it brings."""
    if (quote := _quote(slide)) is not None:
        return replace(read, kind=SlideKind.QUOTE, quote=quote)
    if points := _points(slide):
        return replace(read, kind=SlideKind.POINTS, points=points)
    if numbers := _numbers(slide):
        return replace(read, kind=SlideKind.NUMBERS, points=numbers)
    return read


def family_slides(
    project: CarouselProject, slides: Sequence[SlideDict], language: str
) -> list[FamilySlide]:
    """The slides in order, each with its turn among those of its kind."""
    total = len(slides)
    deck = _Deck(
        project,
        language,
        _roles(project, total),
        artwork_slide_numbers(replace(project, slide_count=total)),
    )
    subjects = tuple(str(slide.get(SUBJECT_KEY) or "") for slide in slides)
    seen: Counter[SlideKind] = Counter()
    argued = 0
    placed = []
    for slide in slides:
        read = _slide(deck, slide)
        order = None
        is_argued = deck.roles.get(int(slide["number"])) in _ARGUED
        if read.kind is SlideKind.TEXT and is_argued:
            argued += 1
            order = argued
        placed.append(
            replace(
                read,
                number=len(placed) + 1,
                total=total,
                turn=seen[read.kind],
                order=order,
                subjects=subjects,
            )
        )
        seen[read.kind] += 1
    return placed


__all__ = ["family_slides"]
