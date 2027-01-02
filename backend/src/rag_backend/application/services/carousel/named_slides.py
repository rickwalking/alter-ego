"""Which slides a person's note is about, and which it wants left alone.

Slide lists are read in forms like "slide 6", "Slides 2 e 6", "slides 2, 3 and 7",
"slides 2-4", "slide nº 5" and "imagem 3". "Não mexa nos slides 2 e 3" names slides too,
but to keep them: a list belongs to the words before it in its sentence, or to the ones
right after it ("o slide 2 não muda", "slide 2: deixe como está").
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

_SLIDE_LIST = re.compile(
    r"\b(?:slides?|imagens|imagem|images?|pictures?|fotos?)\s*(?:n[º°o.]\s*)?#?\s*"
    r"(\d{1,3}(?:\s*(?:,\s*(?:e|and|ou|or)\b|,|/|&|-|\u2013|\be\b|\band\b|\bou\b"
    r"|\bor\b)\s*\d{1,3})*)(?![\d%])",
    flags=re.IGNORECASE,
)
_RANGE = re.compile(r"(\d{1,3})\s*[-\u2013]\s*(\d{1,3})")
_NUMBER = re.compile(r"\d{1,3}")
_SLIDE_WORD, _SLIDES_WORD = "slide", "slides"
_SENTENCE_END = re.compile(r"(?<!\bn)[.!?;]+(?=\s|$)|\n", flags=re.IGNORECASE)
_LEAVE = (
    r"(?:n[ãa]o\s+(?:\w+\s+)?(?:mex\w*|mud\w*|alter\w*|toqu\w*|troqu\w*|refa\w*)"
    r"|sem\s+(?:mexer|mudar|alterar|tocar|trocar)"
    r"|(?:do\s+not|don['\u2019]t|without)\s+"
    r"(?:touch\w*|chang\w*|edit\w*|redraw\w*|alter\w*))"
)
_HOLD = r"(?:mantenha|manter|deixe|deixar|keep|leave)"
_FILLER = (
    r"(?:\s+(?:n?[ao]s?|em|d[aoe]s?|the|on|in|of|nada|anything|imagens|imagem"
    r"|images?|pictures?))*\s*$"
)
_AS_IT_IS = r"(?:como\s+est|igua|intact|as\s+(?:it|they)|unchanged|the\s+same)"
_FINE = (
    r"(?:s[ãa]o|est[ãa]o|est[áa]|ficaram|ficou|are|is|look)\s+(?:\w+\s+)?"
    r"(?:[óo]tim\w*|bom|bons|boas?|perfeit\w*|good|great|fine|perfect)"
)
_LEAVE_BEFORE = re.compile(rf"\b{_LEAVE}{_FILLER}", flags=re.IGNORECASE)
_HOLD_BEFORE = re.compile(rf"\b{_HOLD}{_FILLER}", flags=re.IGNORECASE)
_HOLD_AFTER = re.compile(rf"^\s*(?:$|,?\s*{_AS_IT_IS})", flags=re.IGNORECASE)
_LEAVE_AFTER = re.compile(
    rf"^[\s,]*(?:{_FINE}[\s,]*(?:e\s+|and\s+)?)?"
    rf"(?:{_LEAVE}(?:\s+(?:nel[ae]s?|them|it|nada))?|fica\w*\s+{_AS_IT_IS}\w*)?\s*$",
    flags=re.IGNORECASE,
)
_AS_NOW = (
    rf"(?:{_AS_IT_IS}\w*(?:\s+(?:is|are|est\w+))?|assim|as\s+is|alone"
    r"|do\s+jeito\s+que\s+est\w+)"
)
_TOLD_TO_STAY = (
    rf"^[\s,:\u2013-]*(?:{_LEAVE}(?:\s+(?:nel[ae]s?|them|it|nada))?"
    rf"|{_HOLD}(?:\s+(?:el[ea]s?|ess[ea]s?|it|them|this|that))?(?:\s+{_AS_NOW})?"
    rf"|fica\w*\s+{_AS_NOW})"
)
_STAYS_AT_END = re.compile(rf"{_TOLD_TO_STAY}[\s,]*$", flags=re.IGNORECASE)
_STAYS_BEFORE_NEXT = re.compile(
    rf"{_TOLD_TO_STAY}\s*(?:,|\b(?:e|and|mas|but)\b)[\s,]*"
    r"(?:(?:e|and|mas|but)\b)?\s*(?:(?:[oa]s?|n[oa]s?|the)\s+)?$",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class NamedSlides:
    """The slides of some notes: those to change and those to leave as they are.

    ``written`` are the numbers as they stand after the word "slide", so a range gives
    its two ends.
    """

    wanted: frozenset[int] = frozenset()
    kept: frozenset[int] = frozenset()
    written: frozenset[int] = frozenset()

    def missing(self, slides: Iterable[int]) -> tuple[int, ...]:
        """The numbers written after "slide" that none of ``slides`` has."""
        return tuple(sorted(self.written.difference(slides)))

    def among(self, slides: Iterable[int]) -> frozenset[int] | None:
        """The ones of ``slides`` to change; None when the notes limit nothing."""
        known = frozenset(slides)
        if self.wanted & known:
            return self.wanted & known
        return known - self.kept if self.kept & known and not self.wanted else None


def _numbers(group: str) -> set[int]:
    found: set[int] = set()
    for start, end in _RANGE.findall(group):
        low, high = sorted((int(start), int(end)))
        found.update(range(low, high + 1))
    found.update(int(number) for number in _NUMBER.findall(_RANGE.sub("", group)))
    return {number for number in found if number > 0}


def _is_left_alone(before: str, after: str) -> bool:
    """Whether the words around a list of slides ask to keep them."""
    if _LEAVE_BEFORE.search(before):
        return True
    if _HOLD_BEFORE.search(before):
        return bool(_HOLD_AFTER.match(after))
    return bool(after.strip()) and bool(_LEAVE_AFTER.match(after))


def _is_told_to_stay(after: str, following: re.Match[str] | None) -> bool:
    """Whether the words up to the ``following`` list ask to keep this one."""
    if following is None:
        return bool(_STAYS_AT_END.match(after))
    return bool(_STAYS_BEFORE_NEXT.match(after[: following.start()]))


def _read_sentence(sentence: str) -> tuple[set[int], set[int]]:
    wanted: set[int] = set()
    kept: set[int] = set()
    start = 0
    for match in _SLIDE_LIST.finditer(sentence):
        before, after = sentence[start : match.start()], sentence[match.end() :]
        alone = _is_left_alone(before, after) or _is_told_to_stay(
            after, _SLIDE_LIST.search(after)
        )
        (kept if alone else wanted).update(_numbers(match.group(1)))
        start = match.end()
    return wanted, kept


def _written(note: str) -> set[int]:
    """The numbers after the word "slide"; a picture can be of anything else.

    One "slide" has one number: in "slide 7, 150 characters" the second is no slide.
    """
    found: set[int] = set()
    for match in _SLIDE_LIST.finditer(note):
        word = match.group().lower()
        if word.startswith(_SLIDE_WORD):
            numbers = [int(number) for number in _NUMBER.findall(match.group(1))]
            found.update(numbers if word.startswith(_SLIDES_WORD) else numbers[:1])
    return found


def read_named_slides(notes: Iterable[str]) -> NamedSlides:
    """The slides the notes name. One that is to be changed anywhere is not kept."""
    wanted: set[int] = set()
    kept: set[int] = set()
    written: set[int] = set()
    for note in notes:
        written |= _written(note)
        for sentence in _SENTENCE_END.split(note):
            more, left = _read_sentence(sentence)
            wanted |= more
            kept |= left
    return NamedSlides(frozenset(wanted), frozenset(kept - wanted), frozenset(written))


__all__ = ["NamedSlides", "read_named_slides"]
