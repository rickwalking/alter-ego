"""What the words of a rule do to their sentence."""

from __future__ import annotations

from enum import StrEnum


class RuleKind(StrEnum):
    """What a rule word does to its sentence."""

    NEUTRAL = "neutral"
    USUAL = "usual"
    LIKELY = "likely"
    RARELY = "rarely"
    SOMETIMES = "sometimes"
    SOME = "some"
    MUST = "must"
    WAIVED = "waived"
    BAN = "ban"
    MAY_NOT = "may_not"
    COULD_NOT = "could_not"
    AT_MOST = "at_most"
    AT_LEAST = "at_least"
    EXCEPTION = "exception"
    EVEN_IF = "even_if"
    AS_LONG = "as_long"
    CONDITION = "condition"
    VOID = "void"
    LOSS = "loss"
    EXCLUDED = "excluded"
    NEGATION = "negation"
    ADVICE = "advice"
    HEDGE = "hedge"
    COULD = "could"
    WHEN = "when"
    ENABLES = "enables"
    ONLY = "only"


class AbsoluteKind(StrEnum):
    """A promise no rewrite may bring."""

    ALWAYS = "always"
    GUARANTEE = "guarantee"
    NEVER = "never"


RuleWords = tuple[tuple[RuleKind, tuple[str, ...]], ...]
AbsoluteWords = tuple[tuple[AbsoluteKind, tuple[str, ...]], ...]

__all__ = ["AbsoluteKind", "AbsoluteWords", "RuleKind", "RuleWords"]
