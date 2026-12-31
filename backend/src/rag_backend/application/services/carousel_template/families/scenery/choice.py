"""What the drawing of a slide shows, read from the texts of its carousel.

The rule is a plain look-up of words. It asks no model, so the same texts always give
the same drawing. Give it the Portuguese texts of both versions of a carousel, and both
show the same.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache

from .pieces import Building, Sill, Street
from .subject_words import (
    BOLT_WORDS,
    FIGURATIVE,
    FLOOD_WORDS,
    RAIN_WORDS,
    SILL_TURNS,
    SILL_WORDS,
    STREET_TURNS,
    STREET_WORDS,
    WIND_WORDS,
    WORLD_BUILDINGS,
    WORLD_WORDS,
    World,
)

_COVER_WEIGHT = 3
"""The first slide says what the carousel is about."""

_ENOUGH = 2
"""What it takes to leave the homes: one word in passing is not a subject."""

_WET_SLIDES = 2
"""So many slides about rain make it rain in the whole carousel."""


@dataclass(frozen=True)
class Weather:
    """What the sky does on one slide; nothing of it without a word for it."""

    rain: bool = False
    flood: bool = False
    bolt: bool = False
    wind: bool = False


@dataclass(frozen=True)
class Scene:
    """What one slide shows: its building, another one beside it and two things."""

    building: Building
    beside: Building
    things: tuple[Street, Street]
    weather: Weather


_SHORT_AI = re.compile(r"\b(?:IA|AI)\b")
_LONG_AI = "inteligencia artificial"
"""In small letters the short form is another word in Portuguese."""


def plain(text: str) -> str:
    """``text`` in small letters without accents, and without ways of speaking."""
    parts = unicodedata.normalize("NFD", _SHORT_AI.sub(_LONG_AI, text).lower())
    bare = "".join(each for each in parts if not unicodedata.combining(each))
    return re.sub(FIGURATIVE, " ", bare)


@cache
def _pattern(words: str) -> re.Pattern[str]:
    known = words.replace("*", r"\w*")
    return re.compile(rf"\b(?:{known})\b")


def _found(words: str, text: str) -> int:
    """How many different words of ``words`` are in ``text``."""
    return len(set(_pattern(words).findall(text)))


def _worlds(text: str) -> Counter[World]:
    return Counter({world: _found(words, text) for world, words in WORLD_WORDS.items()})


def _world_of(texts: Sequence[str]) -> World:
    """What the whole carousel is about; the homes when it names no place."""
    total: Counter[World] = Counter()
    for at, text in enumerate(texts):
        for world, found in _worlds(text).items():
            total[world] += found * (_COVER_WEIGHT if at == 0 else 1)
    best, found = max(total.items(), key=lambda each: each[1], default=(World.HOME, 0))
    return best if found >= _ENOUGH else World.HOME


def _own_world(text: str, usual: World) -> World:
    """What one slide is about, where it clearly leaves the subject of the others."""
    found = _worlds(text)
    best = max(found, key=lambda each: found[each])
    is_clear = found[best] >= _ENOUGH and found[best] > found[usual]
    return best if is_clear else usual


def _least_used(offered: Iterable[Building], used: Counter[Building]) -> Building:
    return min(offered, key=lambda each: used[each])


def _buildings(texts: Sequence[str], number: int) -> tuple[Building, Building]:
    """The two buildings of slide ``number``: those shown least on the ones before."""
    usual = _world_of(texts)
    used: Counter[Building] = Counter()
    pair = (Building.TWO_STOREY, Building.NARROW)
    for text in texts[:number] or [""]:
        offered = WORLD_BUILDINGS[_own_world(text, usual)]
        if _found(FLOOD_WORDS, text) and usual is World.HOME:
            offered = tuple(sorted(offered, key=lambda each: each != Building.STILTS))
        first = _least_used(offered, used)
        used[first] += 1
        second = _least_used((each for each in offered if each != first), used)
        pair = (first, second)
    return pair


def _named(rules: Mapping[Street, str], text: str) -> list[Street]:
    return [thing for thing, words in rules.items() if _found(words, text)]


def _things(text: str, number: int, weather: Weather) -> tuple[Street, Street]:
    """Two things for the street: those the text names, then the next in turn."""
    named = [Street.BOAT] if weather.flood else _named(STREET_WORDS, text)
    start = 2 * (number - 1)
    turns = [STREET_TURNS[(start + by) % len(STREET_TURNS)] for by in range(3)]
    first, second, *_ = dict.fromkeys([*named, *turns])
    return first, second


def _weather(texts: Sequence[str], number: int) -> Weather:
    """The weather of slide ``number``; the last one of a carousel is always clear."""
    if number >= len(texts):
        return Weather()
    own = texts[number - 1]
    wet = [bool(_found(RAIN_WORDS, text)) for text in texts]
    flood, bolt = (bool(_found(words, own)) for words in (FLOOD_WORDS, BOLT_WORDS))
    is_wet = wet[0] or sum(wet) >= _WET_SLIDES
    return Weather(
        rain=is_wet or wet[number - 1] or bolt,
        flood=flood,
        bolt=bolt,
        wind=bool(_found(WIND_WORDS, own)),
    )


@cache
def _scene(texts: tuple[str, ...], number: int) -> Scene:
    known = tuple(map(plain, texts))
    own = known[number - 1] if number <= len(known) else ""
    weather = _weather(known, number)
    first, second = _buildings(known, number)
    return Scene(first, second, _things(own, number, weather), weather)


def scene_of(texts: Sequence[str], number: int) -> Scene:
    """What slide ``number``, from 1, of a carousel with these ``texts`` shows."""
    return _scene(tuple(texts), number)


def sills_of(points: Sequence[str]) -> list[Sill]:
    """What is in the window of each of ``points``, each time something else."""
    chosen: list[Sill] = []
    for point in points:
        text = plain(point)
        named = [sill for sill, words in SILL_WORDS.items() if _found(words, text)]
        offered = [*named, *SILL_TURNS, *Sill]
        free = [each for each in offered if each not in chosen]
        chosen.append((free or offered)[0])
    return chosen


__all__ = ["Scene", "Weather", "plain", "scene_of", "sills_of"]
