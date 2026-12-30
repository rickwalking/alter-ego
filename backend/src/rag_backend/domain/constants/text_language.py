"""Words and endings that belong to only one of the two languages.

A word both languages write ("a", "no", "do", "as", "for") is in neither list. The
strong words carry a sentence: pronouns, verbs and links. The weak ones also stand in
terms a Portuguese text borrows, so they never decide alone.
"""

from __future__ import annotations

_ENGLISH_STRONG = (
    "i my mine we our you your he she his her they their it its who what why how "
    "when where which is are was were am be been being have had has did does don't "
    "didn't isn't can't won't could would should will might must not if because but "
    "than then there these those this that never always nobody someone something "
    "nothing everything became before after while until without between about "
)
_ENGLISH_WEAK = (
    "the and of to in on by an or from with into at more less most just only all "
    "every one first new now can get make work better people trust "
)
_PORTUGUESE_STRONG = (
    "eu meu minha meus minhas nós nosso nossa você vocês seu sua seus suas ele ela "
    "eles elas quem quê quando onde qual é são foi foram estava está estou estão "
    "ser sou tem tenho tinha teve não nunca sempre se porque mas isso isto esse "
    "essa este esta ainda já também alguém ninguém nada tudo antes depois enquanto "
    "entre sobre sem para que "
)
_PORTUGUESE_WEAK = (
    "o os e um uma de da dos das na nas nos em com por pelo pela ao aos à às ou "
    "mais menos muito muita todo toda cada como agora hoje novo nova melhor "
    "primeiro "
)
ENGLISH_STRONG = frozenset(_ENGLISH_STRONG.split())
ENGLISH_WEAK = frozenset(_ENGLISH_WEAK.split())
PORTUGUESE_STRONG = frozenset(_PORTUGUESE_STRONG.split())
PORTUGUESE_WEAK = frozenset(_PORTUGUESE_WEAK.split())

ENGLISH_ENDINGS = ("ing", "ed", "tion", "tions", "ness", "ly", "ght", "ship")
PORTUGUESE_ENDINGS = ("ção", "ções", "são", "mente", "dade", "dades", "ância", "ência")
MIN_ENDING_WORD_CHARS = 5

MIN_LANGUAGE_WORDS = 3
"""Fewer words are a label or a term ("Machine learning"), not a sentence."""

MIN_LANGUAGE_SIGNS = 2
MIXED_LANGUAGE_SHARE = 3
"""A text with signs of both is the other language only when those are three to one."""

SHARED_TERMS = (
    "back to back",
    "call to action",
    "chain of thought",
    "do it yourself",
    "end to end",
    "human in the loop",
    "human on the loop",
    "infrastructure as code",
    "jobs to be done",
    "mixture of experts",
    "out of the box",
    "pay as you go",
    "proof of concept",
    "state of the art",
    "tone of voice",
    "top of mind",
    "trial and error",
    "what if",
    "word of mouth",
    "work in progress",
)

__all__ = [
    "ENGLISH_ENDINGS",
    "ENGLISH_STRONG",
    "ENGLISH_WEAK",
    "MIN_ENDING_WORD_CHARS",
    "MIN_LANGUAGE_SIGNS",
    "MIN_LANGUAGE_WORDS",
    "MIXED_LANGUAGE_SHARE",
    "PORTUGUESE_ENDINGS",
    "PORTUGUESE_STRONG",
    "PORTUGUESE_WEAK",
    "SHARED_TERMS",
]
