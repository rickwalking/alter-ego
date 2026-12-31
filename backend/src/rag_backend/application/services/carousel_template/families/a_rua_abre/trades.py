"""Which shop stands on each slide, read from the texts of the carousel.

A plain look-up of words, like the scenery's: the same texts always give the same
street. What a slide names comes first, then what the whole carousel is about, then
quiet things that say nothing about the subject. Food and drink need a word for them.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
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

QUIET = (
    Ware.ARMCHAIR,
    Ware.DESK_LAMP,
    Ware.GARDEN,
    Ware.PAPERS,
    Ware.SOFA,
    Ware.BOOKS,
)
"""What stands in any street, for a carousel whose subject has no shop."""

_INSURANCE = (
    "seguro|seguros|seguradora*|apolice*|inss|auxilio*|beneficio*|cobertura*|"
    "indenizac*|previdenc*|incapacidade|insurance|insurer*|coverage|disability"
)
_OFFICE = (
    Ware.PAPERS,
    Ware.TYPEWRITER,
    Ware.DESK_LAMP,
    Ware.ARMCHAIR,
    Ware.BOOKS,
)

WORLD_WARES: dict[World, tuple[Ware, ...]] = {
    World.HOME: (Ware.SOFA, Ware.GARDEN, Ware.DESK_LAMP, Ware.LADDER),
    World.HEALTH: (
        Ware.PHARMACY,
        Ware.ARMCHAIR,
        Ware.GARDEN,
        Ware.DESK_LAMP,
        Ware.BICYCLE,
        Ware.BOOKS,
        Ware.SOFA,
    ),
    World.LAW: (
        Ware.TYPEWRITER,
        Ware.BALANCE,
        Ware.BOOKS,
        Ware.DESK_LAMP,
        Ware.PAPERS,
        Ware.ARMCHAIR,
    ),
    World.FOOD: (Ware.BREAD, Ware.POT, Ware.COFFEE, Ware.GARDEN),
    World.TECH: (
        Ware.COMPUTER,
        Ware.RADIO,
        Ware.TOOLBOX,
        Ware.DESK_LAMP,
        Ware.BOOKS,
        Ware.TYPEWRITER,
    ),
    World.LEARNING: (Ware.BOOKS, Ware.GLOBE, Ware.DESK_LAMP, Ware.TYPEWRITER),
    World.MONEY: (Ware.REGISTER, Ware.BALANCE, Ware.PAPERS, Ware.BOOKS),
    World.INDUSTRY: (Ware.TOOLBOX, Ware.LADDER, Ware.RADIO, Ware.BICYCLE),
    World.TRAVEL: (Ware.SUITCASES, Ware.GLOBE, Ware.BICYCLE),
    World.COUNTRY: (Ware.GARDEN, Ware.BALANCE, Ware.TOOLBOX),
    World.SELLING: (Ware.REGISTER, Ware.BALANCE, Ware.TAILOR, Ware.PAPERS),
    World.PRESS: (Ware.PAPERS, Ware.RADIO, Ware.TYPEWRITER),
    World.CARS: (Ware.TOOLBOX, Ware.BICYCLE, Ware.LADDER, Ware.RADIO),
}

WARE_WORDS: dict[Ware, str] = {
    Ware.BICYCLE: "bicicleta*|ciclis*|pedalar|bicycle*|bike|bikes|cycling",
    Ware.TAILOR: "costur*|roupa*|tecido*|alfaiate|moda|sewing|tailor|clothes|fashion",
    Ware.POT: "cozinh*|panela*|almoco|jantar|cook*|recipe*|lunch|dinner",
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


def _subject(texts: Sequence[str]) -> tuple[Ware, ...]:
    """The shops of what the whole carousel is about; none when that is not clear."""
    words = [
        *((subject_words.WORLD_WORDS[each], WORLD_WARES[each]) for each in World),
        (_INSURANCE, _OFFICE),
    ]
    found = [
        sum(
            _count(known, text) * (1 if at else _COVER_WEIGHT)
            for at, text in enumerate(texts)
        )
        for known, _ in words
    ]
    most = max(found)
    return words[found.index(most)][1] if most >= _ENOUGH else ()


def _named(text: str) -> list[Ware]:
    """The things that one slide names, the one with most words first."""
    found = {ware: _count(words, text) for ware, words in WARE_WORDS.items()}
    return sorted((each for each in found if found[each]), key=lambda x: -found[x])


@cache
def _street(texts: tuple[str, ...], total: int) -> tuple[Ware, ...]:
    """The shop of every slide, with as many different trades as there are."""
    known = [plain(text) for text in texts][:total]
    used: Counter[Ware] = Counter()
    chosen: dict[int, Ware] = {}
    for at, text in enumerate(known):
        if free := [each for each in _named(text) if not used[each]]:
            chosen[at] = free[0]
            used[free[0]] += 1
    offered = (*_subject(known), *QUIET)
    for at in range(total):
        if at not in chosen:
            chosen[at] = min(offered, key=lambda each: used[each])
            used[chosen[at]] += 1
    return (*(chosen[at] for at in range(total - 1)), chosen[0])


def is_about_food(texts: Sequence[str]) -> bool:
    """Whether ``texts`` name something to eat or to drink."""
    named = {ware for text in texts for ware in _named(plain(text))}
    return bool(named & {Ware.POT, Ware.BREAD, Ware.COFFEE})


def ware_of(texts: Sequence[str], place: tuple[int, int]) -> Ware:
    """The trade at ``place``, a slide's number and how many there are.

    The last slide shows the shop of the first one again, which is open now.
    """
    number, total = place
    return _street(tuple(texts), max(1, total))[number - 1]


__all__ = ["QUIET", "WARE_WORDS", "WORLD_WARES", "is_about_food", "ware_of"]
