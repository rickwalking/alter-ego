"""Dates in an English text that every reader takes for the same day. Pure.

``11/12/2025`` is one day in Brazil and another one in the United States. In English the
month is written as a word. Which day is meant is read in the Portuguese text, which
always puts the day first; where nothing tells, the date stays as it is.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from datetime import date

from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.source_reference import MONTHS_PT
from rag_backend.domain.source_reference import day_text

_FIGURES = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4})(?![\d/])")
_WRITTEN = re.compile(
    rf"(?<!\d)(\d{{1,2}})º?\s+de\s+({'|'.join(MONTHS_PT)})\s+de\s+(\d{{4}})(?!\d)",
    re.IGNORECASE,
)


def _day(year: str, month: int, day: str) -> date | None:
    try:
        return date(int(year), month, int(day))
    except ValueError:
        return None


def _days_in(portuguese: str) -> frozenset[date]:
    """The days a Portuguese text gives."""
    found = [
        _day(year, int(mon), day) for day, mon, year in _FIGURES.findall(portuguese)
    ]
    found += [
        _day(year, MONTHS_PT.index(month.casefold()) + 1, day)
        for day, month, year in _WRITTEN.findall(portuguese)
    ]
    return frozenset(each for each in found if each is not None)


def _meant(
    readings: frozenset[date], known: tuple[frozenset[date], ...]
) -> date | None:
    """The one reading that is possible, or that the first text to name one gives."""
    for days in (readings, *(readings & each for each in known)):
        if len(days) == 1:
            return next(iter(days))
    return None


def with_clear_dates(english: str, *portuguese: str) -> str:
    """``english`` with its dates in figures as ``December 11, 2025``.

    ``portuguese`` are the texts that tell the day from the month, the closest first.
    """
    if not _FIGURES.search(english):
        return english
    known = tuple(_days_in(each) for each in portuguese)

    def write(match: re.Match[str]) -> str:
        first, second, year = match.groups()
        days = (_day(year, int(second), first), _day(year, int(first), second))
        readings = frozenset(each for each in days if each is not None)
        meant = _meant(readings, known)
        return match[0] if meant is None else day_text(meant.isoformat(), LANGUAGE_EN)

    return _FIGURES.sub(write, english)


def _texts(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for each in value.values():
            yield from _texts(each)
    elif isinstance(value, list):
        for each in value:
            yield from _texts(each)


def text_of(value: object) -> str:
    """Every text in ``value``, one per line."""
    return "\n".join(_texts(value))


def clear_dates_in(value: object, *portuguese: str) -> object:
    """``value`` with the dates of every text in it written clearly."""
    if isinstance(value, str):
        return with_clear_dates(value, *portuguese)
    if isinstance(value, dict):
        return {key: clear_dates_in(each, *portuguese) for key, each in value.items()}
    if isinstance(value, list):
        return [clear_dates_in(each, *portuguese) for each in value]
    return value


__all__ = ["clear_dates_in", "text_of", "with_clear_dates"]
