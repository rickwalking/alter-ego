"""Whether a text of a finished slide is, as a whole or in part, in the other language.

The contract's own rule needs two marker words, so a short English title in the
Portuguese column ("Impressing less could strengthen the relationship") passed it. Here
one word that only the other language has is enough, as long as the text has none of its
own. What stands in quotes is a name or a citation and is not read.
"""

from __future__ import annotations

import re

from rag_backend.application.services.carousel.copy_hygiene_text import plain_text
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.carousel_autofix import PORTUGUESE_ACCENTS
from rag_backend.domain.constants.carousel_presentation import VIOLATION_WRONG_LANGUAGE
from rag_backend.domain.constants.final_review_checks import (
    ENGLISH_ONLY_WORDS,
    MIN_PORTUGUESE_WORDS,
    MIN_WORDS_OF_A_PART,
    MIN_WORDS_OF_A_TITLE,
    POINT_LANGUAGE_MIXED,
    PORTUGUESE_ONLY_WORDS,
)

_WORD = re.compile(r"[^\W\d_]+")
_QUOTED = re.compile(r"\"[^\"]*\"|\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb")
_PART_END = re.compile(r"[.,:;!?…()\n]+")
_ENGLISH_I = re.compile(r"\bI(?=\s+[a-z])")


def _count(words: list[str], known: frozenset[str]) -> int:
    return sum(1 for word in words if word in known)


def _is_portuguese_word(word: str) -> bool:
    return word in PORTUGUESE_ONLY_WORDS or bool(set(word) & set(PORTUGUESE_ACCENTS))


def _is_other(text: str, language: str) -> bool:
    """Whether the whole text is in the other language.

    A capital marks a name ("The Verge testa Gemini"), so only small words count in a
    Portuguese text. An English text needs two Portuguese words: a place has one.
    """
    words = _WORD.findall(text)
    lowered = [word.casefold() for word in words]
    if len(words) < MIN_WORDS_OF_A_TITLE:
        return False
    if language == LANGUAGE_PT:
        english = _count(words, ENGLISH_ONLY_WORDS) + len(_ENGLISH_I.findall(text))
        return english > 0 and not any(map(_is_portuguese_word, lowered))
    portuguese = _count(lowered, PORTUGUESE_ONLY_WORDS)
    return portuguese >= MIN_PORTUGUESE_WORDS and not _count(
        lowered, ENGLISH_ONLY_WORDS
    )


def _is_other_part(part: str, language: str) -> bool:
    """A part counts only when at least half of its words belong to the other language."""
    lowered = [word.casefold() for word in _WORD.findall(part)]
    if len(lowered) < MIN_WORDS_OF_A_PART:
        return False
    if language == LANGUAGE_PT:
        english = _count(lowered, ENGLISH_ONLY_WORDS) + len(_ENGLISH_I.findall(part))
        return english * 2 >= len(lowered) and not any(
            map(_is_portuguese_word, lowered)
        )
    portuguese = _count(lowered, PORTUGUESE_ONLY_WORDS)
    return portuguese >= MIN_PORTUGUESE_WORDS and portuguese * 2 >= len(lowered)


def language_code(text: str, language: str) -> str | None:
    """The code of what is wrong with the language of ``text``; None when it is right."""
    read = _QUOTED.sub(" ", plain_text(text))
    if _is_other(read, language):
        return VIOLATION_WRONG_LANGUAGE
    if any(_is_other_part(part, language) for part in _PART_END.split(read)):
        return POINT_LANGUAGE_MIXED
    return None


__all__ = ["language_code"]
