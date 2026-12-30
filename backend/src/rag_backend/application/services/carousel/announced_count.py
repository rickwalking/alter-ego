"""The number of items a cover or a last slide says, against what the carousel shows.

The items are one list of at most four, or one on each content slide. Which slides hold
an item cannot be known, so a number is only false when no list has that size, there are
fewer content slides than that, no title numbers its item that far and the sentence does
not name them itself. The true number
is the list right after the cover, or a list that counts the same thing; otherwise it is
how many content slides there are.

Pure: no DB, no LLM.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel.editorial_distribution_constants import (
    SLIDE_DRAFT_TEXT_KEY,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    ITEM_LISTS,
    complete_items,
    items_of,
)
from rag_backend.domain.constants.carousel import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CONTENT,
    SLIDE_TYPE_CTA,
    SLIDE_TYPE_INTRO,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.carousel_autofix import FILL_MAX_ITEMS, FILL_MIN_ITEMS
from rag_backend.domain.promised_count import (
    PromisedCount,
    announces_items,
    names_them,
    ordinals_said,
    promised_counts,
    the_only_count,
    with_count,
)

_TYPE_KEYS = ("slide_type", "type")
_TITLES = ("heading", "title")
_TEXTS = (*_TITLES, "body", SLIDE_DRAFT_TEXT_KEY, "tldr_strip")
_ITEM_TEXTS = ("title", "body")
_ANNOUNCING = frozenset({SLIDE_TYPE_INTRO, SLIDE_TYPE_CTA})
_LIST_TYPES = frozenset({SLIDE_TYPE_SUMMARY, SLIDE_TYPE_CLOSING})
_LOCALE_KEYS = (PRESENTATION_PT_KEY, PRESENTATION_EN_KEY)

Payload = Mapping[str, object]
_Said = tuple[int, str]


@dataclass(frozen=True)
class FalseAnnouncement:
    """A text that promises other items than the carousel shows."""

    position: int
    field: str
    promised: PromisedCount
    shown: int


def _type_of(payload: Payload) -> str:
    return next((str(payload[key]) for key in _TYPE_KEYS if payload.get(key)), "")


def _shown(payload: Payload) -> int:
    """The points a slide draws; 0 for fewer than a list has."""
    size = max(complete_items(payload, name) for name in ITEM_LISTS)
    return min(size, FILL_MAX_ITEMS) if size >= FILL_MIN_ITEMS else 0


def _thing(promised: PromisedCount) -> str:
    """What is counted, without the word before it: "quick tips" are tips."""
    return promised.noun.split()[-1]


def _said(payload: Payload, fields: Sequence[str]) -> Iterator[tuple[str, str]]:
    for field in fields:
        text = payload.get(field)
        if isinstance(text, str) and text:
            yield field, text


@dataclass(frozen=True)
class _Deck:
    """What one language of a carousel shows."""

    payloads: tuple[Payload, ...]

    @property
    def is_whole(self) -> bool:
        """Whether every slide is there and every list slide has its points."""
        types = {_type_of(each) for each in self.payloads}
        return {SLIDE_TYPE_INTRO, SLIDE_TYPE_CONTENT} <= types and all(
            _shown(each) for each in self.payloads if _type_of(each) in _LIST_TYPES
        )

    @property
    def slides(self) -> int:
        """The slides that may each show one item."""
        return sum(_type_of(each) == SLIDE_TYPE_CONTENT for each in self.payloads)

    def delivers(self, value: int) -> bool:
        if value < FILL_MIN_ITEMS or value <= self.slides:
            return True
        return any(_shown(each) == value for each in self.payloads)

    def numbered(self) -> frozenset[int]:
        """The places the titles give their items ("quinto erro")."""
        return frozenset(
            place
            for each in self.payloads
            if _type_of(each) not in _ANNOUNCING
            for _, text in _said(each, _TITLES)
            for place in ordinals_said(text)
        )

    def counted_by_a_list(self, thing: str) -> int:
        """The points of the list slide whose title counts the same thing."""
        for each in self.payloads:
            things = {
                _thing(found)
                for _, text in _said(each, _TITLES)
                for found in promised_counts(text)
            }
            if thing in things and _shown(each) and _type_of(each) not in _ANNOUNCING:
                return _shown(each)
        return 0

    def reported(self) -> set[_Said]:
        """What the slides between the first and the last count in their texts."""
        texts = [
            text
            for each in self.payloads
            if _type_of(each) == SLIDE_TYPE_CONTENT
            for _, text in _said(each, _TEXTS)
        ]
        texts += [
            str(item.get(key) or "")
            for each in self.payloads
            for name in ITEM_LISTS
            for item in items_of(each, name)
            for key in _ITEM_TEXTS
        ]
        return {
            (at.value, _thing(at)) for text in texts for at in promised_counts(text)
        }

    def true_count(self, thing: str) -> int:
        if own := self.counted_by_a_list(thing):
            return own
        types = [_type_of(each) for each in self.payloads]
        sizes = [_shown(each) for each in self.payloads]
        first = next((at for at, size in enumerate(sizes) if size), len(sizes))
        if first < types.index(SLIDE_TYPE_CONTENT):
            return sizes[first]
        if self.slides >= FILL_MIN_ITEMS:
            return self.slides
        return sizes[first] if first < len(sizes) else 0


def _announced(deck: _Deck) -> Iterator[tuple[int, str, str, PromisedCount]]:
    for position, payload in enumerate(deck.payloads):
        if _type_of(payload) in _ANNOUNCING:
            for field, text in _said(payload, _TEXTS):
                for promised in promised_counts(text):
                    yield position, field, text, promised


def _false_numbers(
    deck: _Deck, delivered: frozenset[int]
) -> tuple[FalseAnnouncement, ...]:
    if not deck.is_whole:
        return ()
    announced = list(_announced(deck))
    reported = deck.reported()
    false = {
        (promised.value, thing): deck.true_count(thing)
        for _, _, text, promised in announced
        for thing in [_thing(promised)]
        if not deck.delivers(promised.value)
        and promised.value not in delivered
        and (promised.value, thing) not in reported
        and not names_them(text, promised)
        and (announces_items(text, promised) or deck.counted_by_a_list(thing))
    }
    return tuple(
        FalseAnnouncement(position, field, promised, shown)
        for position, field, _, promised in announced
        if (shown := false.get((promised.value, _thing(promised)), 0))
    )


def false_announcements(
    payloads: Sequence[Payload],
) -> tuple[FalseAnnouncement, ...]:
    """The numbers on the first and the last slide that the carousel does not show.

    A number that opens a sentence is a promise, and so is one a list counts too. The
    same number of the same thing is then false wherever these slides say it.
    """
    deck = _Deck(tuple(payloads))
    return _false_numbers(deck, deck.numbered())


def _settled(
    payloads: Sequence[Payload], found: Sequence[FalseAnnouncement]
) -> list[dict[str, object]]:
    settled = [dict(each) for each in payloads]
    for each in reversed(found):
        payload = settled[each.position]
        text = str(payload[each.field])
        payload[each.field] = with_count(text, each.promised, each.shown)
    return settled


def with_true_announcements(payloads: Sequence[Payload]) -> list[dict[str, object]]:
    """The slides of one language whose first and last count what is shown."""
    return _settled(payloads, false_announcements(payloads))


def _in_step(
    payloads: Sequence[Payload], other: Sequence[FalseAnnouncement]
) -> Iterator[FalseAnnouncement]:
    """The same false numbers in the other language, however the sentence is built."""
    for each in other:
        value = each.promised.value
        text = str(payloads[each.position].get(each.field) or "")
        same = [at for at in promised_counts(text) if at.value == value]
        only = the_only_count(text, value)
        for promised in same or ([only] if only else []):
            yield replace(each, promised=promised)


def _told(deck: _Deck) -> frozenset[int]:
    """The numbers one language numbers or reports, true in the other one too."""
    return deck.numbered() | {value for value, _ in deck.reported()}


def false_in_languages(
    slides: Sequence[Payload],
) -> dict[str, tuple[FalseAnnouncement, ...]]:
    """The false numbers of localized slides, by the key of their language.

    A text has one true number: the Portuguese slides decide it for both.
    """
    portuguese, english = (
        _Deck(tuple(as_dict(each.get(key)) or {} for each in slides))
        for key in _LOCALE_KEYS
    )
    told = _told(portuguese) | _told(english)
    first, second = (_false_numbers(deck, told) for deck in (portuguese, english))
    return {
        PRESENTATION_PT_KEY: _one_each([
            *first,
            *_in_step(portuguese.payloads, second),
        ]),
        PRESENTATION_EN_KEY: _one_each([*_in_step(english.payloads, first), *second]),
    }


def _one_each(found: Sequence[FalseAnnouncement]) -> tuple[FalseAnnouncement, ...]:
    """One finding for each number, the first one given, in reading order."""
    places: dict[tuple[int, str, tuple[int, int]], FalseAnnouncement] = {}
    for each in found:
        places.setdefault((each.position, each.field, each.promised.span), each)
    return tuple(places[place] for place in sorted(places))


def settle_announcements(
    slides: Sequence[Payload],
) -> list[dict[str, object]]:
    """Localized slides whose first and last one count what is shown."""
    settled = [dict(each) for each in slides]
    for key, found in false_in_languages(slides).items():
        if found:
            payloads = _settled(
                [as_dict(each.get(key)) or {} for each in slides], found
            )
            for position in {each.position for each in found}:
                settled[position][key] = payloads[position]
    return settled


__all__ = [
    "FalseAnnouncement",
    "false_announcements",
    "false_in_languages",
    "settle_announcements",
    "with_true_announcements",
]
