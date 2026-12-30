"""Figures and deadlines of a text, compared with those of its source.

"trinta dias", "30 (trinta) dias" and "30 days" are the same deadline, and "metade" is
the same share as "50%", so a figure is compared by value and unit.
"""

from __future__ import annotations

import re

_SMALL = {
    "dois": 2,
    "duas": 2,
    "três": 3,
    "quatro": 4,
    "cinco": 5,
    "seis": 6,
    "sete": 7,
    "oito": 8,
    "nove": 9,
    "dez": 10,
    "doze": 12,
    "quinze": 15,
    "dezoito": 18,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twelve": 12,
    "fifteen": 15,
    "eighteen": 18,
}
_TENS = {
    "vinte": 20,
    "trinta": 30,
    "quarenta": 40,
    "cinquenta": 50,
    "sessenta": 60,
    "setenta": 70,
    "oitenta": 80,
    "noventa": 90,
    "cento": 100,
    "cem": 100,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_VALUES = {**_SMALL, **_TENS, "um": 1, "uma": 1, "one": 1}
_WORDS = "|".join(sorted(_VALUES, key=len, reverse=True))
_NUMBER_WORDS = re.compile(
    rf"\b(?:{_WORDS})\b(?:(?: e |-| )(?:{_WORDS})\b)*", re.IGNORECASE
)
_ALONE = frozenset({"um", "uma", "one"})
_ONE_BEFORE_UNIT = re.compile(
    r"\b(?:um|uma|one)(?= (?:anos?|mês|meses|year|month)\b)", re.IGNORECASE
)
_REPEATED = re.compile(r"\b(\d{1,9})(%?) \(\s*\d{1,9}%?\s*\)")
_ONE_REPEATED = re.compile(r"\b1 \((?:um|uma|one)\)", re.IGNORECASE)
_PER_CENT = re.compile(r"\s*\b(?:por cento|per ?cent)\b", re.IGNORECASE)
_SHARES = (
    (re.compile(r"\b(?:metade|half)\b", re.IGNORECASE), "50%"),
    (
        re.compile(
            r"\b(?:3/4|3 quartos|3 quarters|3 fourths|3-quarters)\b", re.IGNORECASE
        ),
        "75%",
    ),
    (re.compile(r"\b(?:um terço|1/3|(?:a|one) third)\b", re.IGNORECASE), "33%"),
)
_YEAR = "year"
_UNITS = {
    "dia": "day",
    "dias": "day",
    "day": "day",
    "days": "day",
    "mês": "month",
    "meses": "month",
    "month": "month",
    "months": "month",
    "ano": _YEAR,
    "anos": _YEAR,
    "year": _YEAR,
    "years": _YEAR,
    "hora": "hour",
    "horas": "hour",
    "hour": "hour",
    "hours": "hour",
}
_DEADLINE = re.compile(
    rf"\b(\d{{1,9}})[ -](?:(?:úteis|corridos|business) )?({'|'.join(_UNITS)})\b",
    re.IGNORECASE,
)
_NOT_A_DEADLINE_BEFORE = re.compile(r"\b(?:há|faz) (?:mais de )?$", re.IGNORECASE)
_AN_AGE_BEFORE = re.compile(
    r"\b(?:tem|tinha|aged?|is|turned|(?:homem|mulher|pessoa) de) $", re.IGNORECASE
)
_A_DEADLINE_AFTER = re.compile(r"^ (?:para|to)\b", re.IGNORECASE)
_NOT_A_DEADLINE_AFTER = re.compile(
    r"^ (?:atrás|ago|de idade|de casad|old)", re.IGNORECASE
)
_NEARBY = 60
_PERCENT = re.compile(r"\b(\d{1,9}(?:[.,]\d{1,9})?)\s?%")
_SPLIT_BETWEEN_PEOPLE = re.compile(
    r"^ (?:(?:para|ao|à|aos|às|to|for) (?:(?:o|a|os|as|the|each|cada) )?"
    r"(?:cônjuge|filh|herdeir|benefici|mãe|pai|irm|espos|marid|spouse|child|heir"
    r"|mother|father|wife|husband|son|daughter|one|um)"
    r"|(?:e|and) \d+% (?:entre|para|between|to))",
    re.IGNORECASE,
)
_AFTER_A_SPLIT = re.compile(r"\d+% (?:e|and) $", re.IGNORECASE)
_CROWD = re.compile(
    r"\b(\d{1,9}) (?:em|de) cada (\d{1,9})\b"
    r"|\b(\d{1,9}) (?:in|out of) (?:every )?(\d{1,9})\b"
    r"|\b(?:a maioria|a maior parte) d[aeo]s?\b|\bmost (?:people|families|policies)\b"
    r"|\bmetade d[ao]s (?:famílias|pessoas|apólices|segurad[oa]s"
    r"|brasileir[oa]s|pedidos)\b"
    r"|\b(?:um|1) terço d[ao]s\b|\b(?:a|one|1) third of\b"
    r"|\bhalf of (?:all )?(?:the )?(?:famil|people|polic|claims|requests)\w*"
    r"|\b(\d{1,9}(?:[.,]\d{1,9})?) (?:mil|[mb]ilh(?:ão|ões)"
    r"|thousand|million|billion)\b",
    re.IGNORECASE,
)


def _value(found: re.Match[str]) -> str:
    words = re.split(r" e |-| ", found.group().lower())
    if len(words) == 1 and words[0] in _ALONE:
        return found.group()
    return str(sum(_VALUES[word] for word in words))


def in_digits(text: str) -> str:
    """``text`` with its number words and "por cento" written as figures."""
    text = _PER_CENT.sub("%", text)
    text = _ONE_REPEATED.sub("1", text)
    text = _ONE_BEFORE_UNIT.sub("1", text)
    text = _NUMBER_WORDS.sub(_value, text)
    return _REPEATED.sub(r"\1\2", text)


def _with_shares(source: str) -> str:
    """A source in figures, where "metade" also supports "50%"."""
    text = in_digits(source)
    for pattern, share in _SHARES:
        text = pattern.sub(share, text)
    return text


def _around(text: str, found: re.Match[str]) -> tuple[str, str]:
    start, end = found.span()
    return text[max(0, start - _NEARBY) : start], text[end : end + _NEARBY]


def _is_deadline(text: str, found: re.Match[str]) -> bool:
    before, after = _around(text, found)
    is_age = (
        _UNITS[found.group(2).lower()] == _YEAR
        and _AN_AGE_BEFORE.search(before) is not None
        and _A_DEADLINE_AFTER.match(after) is None
    )
    return (
        not is_age
        and _NOT_A_DEADLINE_BEFORE.search(before) is None
        and _NOT_A_DEADLINE_AFTER.match(after) is None
    )


def _is_example_split(text: str, found: re.Match[str]) -> bool:
    before, after = _around(text, found)
    return (
        _SPLIT_BETWEEN_PEOPLE.match(after) is not None
        or _AFTER_A_SPLIT.search(before) is not None
    )


def _deadlines(text: str) -> set[tuple[str, str]]:
    return {
        (found.group(1), _UNITS[found.group(2).lower()])
        for found in _DEADLINE.finditer(text)
    }


def unsupported_figures(text: str, source: str) -> list[str]:
    """The deadlines, percentages and head counts of ``text`` absent from ``source``."""
    text, source = in_digits(text), _with_shares(source)
    deadlines = _deadlines(source)
    percents = {found.group(1) for found in _PERCENT.finditer(source)}
    crowds = {found.group().lower() for found in _CROWD.finditer(source)}
    wrong = [
        found.group()
        for found in _DEADLINE.finditer(text)
        if (found.group(1), _UNITS[found.group(2).lower()]) not in deadlines
        and _is_deadline(text, found)
    ]
    wrong += [
        found.group()
        for found in _PERCENT.finditer(text)
        if found.group(1) not in percents and not _is_example_split(text, found)
    ]
    wrong += [
        found.group()
        for found in _CROWD.finditer(text)
        if found.group().lower() not in crowds
        and "R$" not in text[max(0, found.start() - 4) : found.start()]
    ]
    return wrong


__all__ = ["in_digits", "unsupported_figures"]
