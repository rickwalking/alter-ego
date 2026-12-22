"""Generic wording a reader recognizes as machine-made, found without a model."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from rag_backend.domain.constants.slop_rules import (
    SLOP_CLICHE,
    SLOP_CONTRAST,
    SLOP_STOCK_PHRASE,
    SLOP_TRIAD,
)

_MARKUP = re.compile(r"<[^>]+>|\*\*")
_WORD = re.compile(r"[a-z]+")
_MIN_LETTERS = 4
_STEM_LETTERS = 5
_GENERIC_WORDS = frozenset(
    _WORD.findall("""
    agora ainda alem algo alguem algum alguma antes aquela aquele aqui assim cada
    coisa coisas como contra dela dele deles depois desde dessa desse desta deste
    disso disto entao entre essa essas esse esses esta estao estas este estes fazer
    foram importa importante importantes isso isto mais melhor mesma mesmo muita
    muito muitos nada nessa nesse nesta neste nossa nosso nunca onde para passo
    passos pela pelo pode podem ponto porque precisa quais qual qualquer quando
    quanto quase quem saber saiba sempre sera seus sobre suas tambem tanto tenha
    teria toda todas todo todos tudo vamos veja verdade voce voces
    """)
)
_STOCK_PHRASES = (
    "no mundo de hoje",
    "no mundo atual",
    "nos dias de hoje",
    "em um mundo cada vez mais",
    "num mundo cada vez mais",
    "vamos mergulhar",
    "mergulhe no",
    "mergulhe na",
    "divisor de águas",
    "virada de chave",
    "para o próximo nível",
    "a chave para o sucesso",
    "in today's world",
    "in today's fast-paced",
    "in an ever-changing",
    "in a world where",
    "let's dive in",
    "dive into",
    "game changer",
    "game-changer",
    "unlock the power",
    "to the next level",
    "the key to success",
)
_CONTRASTS = (
    re.compile(
        r"\bnão (?:é|são|foi|se trata de|se trata) (?:só|apenas|somente|simplesmente)\b"
        r"[^.!?]{1,120}?[,;:.\u2013\u2014] ?(?:é|são|foi|mas|trata-se|se trata)\b"
    ),
    re.compile(
        r"(?:\bnot|n't) (?:just|only|merely|simply)\b"
        r"[^.!?]{1,120}?[,;:.\u2013\u2014] ?"
        r"(?:but\b|(?:it|they|this|that)(?:'s|'re| is| are)\b)"
    ),
)
_TRIAD = re.compile(
    r"(?:^|(?<=[.!?] ))[^\W\d_]+[.!] [^\W\d_]+[.!] [^\W\d_]+(?:[.!](?= |$)|$)"
)


@dataclass(frozen=True)
class SlopFinding:
    """One broken rule and the words that break it."""

    code: str
    excerpt: str


def _plain(text: str) -> str:
    """The words a reader sees, on one line, with straight apostrophes."""
    return " ".join(_MARKUP.sub("", text).replace("\u2019", "'").split())


def _folded(text: str) -> str:
    """``text`` without case or accents."""
    split = unicodedata.normalize("NFKD", _plain(text).casefold())
    return "".join(each for each in split if not unicodedata.combining(each))


def _phrases(text: str, phrases: Iterable[str]) -> list[str]:
    """The ``phrases`` found in ``text`` as whole words."""
    folded = _folded(text)
    return [
        phrase
        for phrase in phrases
        if re.search(rf"(?<!\w){re.escape(_folded(phrase))}(?!\w)", folded)
    ]


def slop_in_text(text: str, cliches: Sequence[str] = ()) -> list[SlopFinding]:
    """The generic wording of ``text``; ``cliches`` are the profile's banned phrases."""
    plain = _plain(text)
    built = [
        SlopFinding(code, found.group().strip())
        for code, pattern in (
            *((SLOP_CONTRAST, each) for each in _CONTRASTS),
            (SLOP_TRIAD, _TRIAD),
        )
        for found in pattern.finditer(
            plain.casefold() if code == SLOP_CONTRAST else plain
        )
    ]
    return [
        *(SlopFinding(SLOP_CLICHE, each) for each in _phrases(text, cliches)),
        *(
            SlopFinding(SLOP_STOCK_PHRASE, each)
            for each in _phrases(text, _STOCK_PHRASES)
        ),
        *built,
    ]


def subject_stems(texts: Iterable[str]) -> frozenset[str]:
    """How each word that carries meaning in ``texts`` begins."""
    return frozenset(
        word[:_STEM_LETTERS]
        for text in texts
        for word in _WORD.findall(_folded(text))
        if len(word) >= _MIN_LETTERS and word not in _GENERIC_WORDS
    )


def is_generic_heading(heading: str, subject: frozenset[str]) -> bool:
    """Whether ``heading`` shares no word with the subject it should announce."""
    return bool(heading.strip() and subject) and not subject_stems([heading]) & subject


__all__ = ["SlopFinding", "is_generic_heading", "slop_in_text", "subject_stems"]
