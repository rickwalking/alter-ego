"""Which shop stands on each slide, read from the texts of the carousel.

A plain look-up of words, like the scenery's: the same texts always give the same
street. What a slide names comes first, then what the whole carousel is about, then a
street of trades that says nothing about the subject.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from functools import cache

from rag_backend.application.services.carousel_template.families.scenery import (
    subject_words,
)
from rag_backend.application.services.carousel_template.families.scenery.choice import (
    plain,
)

from .wares import Ware

World = subject_words.World

_COVER_WEIGHT = 3
_ENOUGH = 2
"""One word in passing is not a subject."""

STREET = (
    Ware.BICYCLE,
    Ware.TAILOR,
    Ware.ARMCHAIR,
    Ware.POT,
    Ware.DESK_LAMP,
    Ware.RADIO,
    Ware.LADDER,
    Ware.SOFA,
    Ware.GARDEN,
    Ware.COFFEE,
)
"""The trades of any street, for a carousel whose subject has no shop."""

WORLD_WARES: dict[World, tuple[Ware, ...]] = {
    World.HOME: STREET,
    World.HEALTH: (
        Ware.PHARMACY,
        Ware.ARMCHAIR,
        Ware.GARDEN,
        Ware.DESK_LAMP,
        Ware.BICYCLE,
        Ware.BOOKS,
        Ware.SOFA,
        Ware.COFFEE,
    ),
    World.LAW: (
        Ware.TYPEWRITER,
        Ware.BALANCE,
        Ware.BOOKS,
        Ware.DESK_LAMP,
        Ware.PAPERS,
        Ware.ARMCHAIR,
        Ware.COFFEE,
    ),
    World.FOOD: (Ware.BREAD, Ware.POT, Ware.COFFEE, Ware.GARDEN),
    World.TECH: (
        Ware.COMPUTER,
        Ware.RADIO,
        Ware.TOOLBOX,
        Ware.DESK_LAMP,
        Ware.BOOKS,
        Ware.TYPEWRITER,
        Ware.COFFEE,
    ),
    World.LEARNING: (Ware.BOOKS, Ware.GLOBE, Ware.DESK_LAMP, Ware.TYPEWRITER),
    World.MONEY: (Ware.REGISTER, Ware.BALANCE, Ware.PAPERS, Ware.BOOKS, Ware.COFFEE),
    World.INDUSTRY: (Ware.TOOLBOX, Ware.LADDER, Ware.RADIO, Ware.BICYCLE),
    World.TRAVEL: (Ware.SUITCASES, Ware.GLOBE, Ware.BICYCLE, Ware.COFFEE),
    World.COUNTRY: (Ware.GARDEN, Ware.BREAD, Ware.BALANCE, Ware.TOOLBOX),
    World.SELLING: (Ware.REGISTER, Ware.BALANCE, Ware.TAILOR, Ware.PAPERS),
    World.PRESS: (Ware.PAPERS, Ware.RADIO, Ware.TYPEWRITER, Ware.COFFEE),
    World.CARS: (Ware.TOOLBOX, Ware.BICYCLE, Ware.LADDER, Ware.RADIO),
}

WARE_WORDS: dict[Ware, str] = {
    Ware.BICYCLE: "bicicleta*|ciclis*|pedalar|bicycle*|bike|bikes|cycling",
    Ware.TAILOR: "costur*|roupa*|tecido*|alfaiate|moda|sewing|tailor|clothes|fashion",
    Ware.POT: "cozinh*|panela*|receita*|almoco|jantar|cook*|recipe*|lunch|dinner",
    Ware.RADIO: "radio|podcast*|musica|music",
    Ware.COMPUTER: "computador*|notebook*|software|programa*|codigo|computer*|"
    "laptop*|code|coding|program*",
    Ware.BOOKS: "livro*|leitura|estud*|biblioteca|book|books|reading|study*|library",
    Ware.TYPEWRITER: "contrato*|clausula*|minuta|redacao|contract*|clause*|writing",
    Ware.GARDEN: "planta|plantas|jardim|horta|plant|plants|garden*",
    Ware.SUITCASES: "viage*|viaj*|mala|malas|ferias|travel*|trip|trips|luggage",
    Ware.PHARMACY: "remedio*|medicament*|farmacia*|vacina*|medicine*|pharmacy|vaccin*",
    Ware.BREAD: "pao|paes|padaria*|bolo|bolos|forno|bread|bakery|cake|cakes|oven",
    Ware.TOOLBOX: "ferramenta*|conserto|consertar|oficina*|tool|tools|repair*",
    Ware.GLOBE: "geografia|geography",
    Ware.COFFEE: "cafe|cafes|coffee",
    Ware.LADDER: "reforma da casa|pintura|pintar|painting",
    Ware.PAPERS: "jornal|jornais|imprensa|newspaper*|magazine*",
    Ware.REGISTER: "loja|lojas|vendas|varejo|store|stores|sales|retail",
    Ware.SOFA: "sofa|sofas|movel|moveis|furniture",
}
"""Words that name a thing outright."""


def _count(words: str, text: str) -> int:
    known = words.replace("*", r"\w*")
    return len(set(re.findall(rf"\b(?:{known})\b", text)))


def _world(texts: Sequence[str]) -> World:
    """What the carousel is about; the homes when it names nothing clearly."""
    found: Counter[World] = Counter()
    for at, text in enumerate(texts):
        weight = 1 if at else _COVER_WEIGHT
        for world, words in subject_words.WORLD_WORDS.items():
            found[world] += weight * _count(words, text)
    best, weight = max(found.items(), key=lambda each: each[1], default=(World.HOME, 0))
    return best if weight >= _ENOUGH else World.HOME


def _offered(text: str, world: World) -> Iterator[Ware]:
    """What suits one slide, the best first."""
    named = {ware: _count(words, text) for ware, words in WARE_WORDS.items()}
    yield from sorted((each for each in named if named[each]), key=lambda x: -named[x])
    yield from WORLD_WARES[world]
    yield from STREET


@cache
def _street(texts: tuple[str, ...], total: int) -> tuple[Ware, ...]:
    """The shop of every slide, each trade once until all of them were there."""
    known = [plain(text) for text in texts]
    world = _world(known)
    chosen: list[Ware] = []
    for at in range(total):
        offered = list(_offered(known[at] if at < len(known) else "", world))
        free = (each for each in offered if each not in chosen)
        chosen.append(next(free, STREET[at % len(STREET)]))
    return (*chosen[:-1], chosen[0])


def ware_of(texts: Sequence[str], place: tuple[int, int]) -> Ware:
    """The trade at ``place``, a slide's number and how many there are.

    The last slide shows the shop of the first one again, which is open now.
    """
    number, total = place
    return _street(tuple(texts), max(1, total))[number - 1]


__all__ = ["STREET", "WARE_WORDS", "WORLD_WARES", "ware_of"]
