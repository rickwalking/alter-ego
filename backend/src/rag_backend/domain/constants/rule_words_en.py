"""The rule words of an English text, as patterns, in the order they are read."""

from __future__ import annotations

from rag_backend.domain.constants.rule_kinds import (
    AbsoluteKind,
    AbsoluteWords,
    RuleKind,
    RuleWords,
)

_EN_MAY = r"(?:may|can|could|might)"
_EN_NOT = r"(?:not|n't)"
_EN_LOOK = (
    r"(?:check|see|know|ask|find out|verify|confirm|look|tell|learn|understand"
    r"|show|identif|say)\w*"
)

_EN_WHERE = r"(?: (?:with|in|on|at)(?: [\w'-]+){1,2})?"

RULE_WORDS_EN: RuleWords = (
    (
        RuleKind.NEUTRAL,
        (
            r"not (?:only|just)\b(?=[^.!?;]*\b(?:but|also)\b)",
            rf"{_EN_LOOK}{_EN_WHERE} (?:if|when)",
            r"ask\w* (?:the|your) [\w'-]+ if",
            r"guaranteed (?:interest|sum)",
        ),
    ),
    (
        RuleKind.SOMETIMES,
        (
            r"not always",
            r"sometimes",
            r"in some cases",
            r"not (?:all|every|everyone|everybody|everything)",
        ),
    ),
    (RuleKind.SOME, (r"some", r"certain", r"a few", r"part of")),
    (RuleKind.LIKELY, (r"likely", r"probabl[ey]")),
    (RuleKind.RARELY, (r"unlikely", r"rarely", r"hardly", r"seldom", r"almost never")),
    (
        RuleKind.USUAL,
        (
            r"in general",
            r"generally",
            r"as a (?:general )?rule",
            r"often",
            r"usually",
            r"normally",
            r"typically",
            r"almost always",
            r"tends? to",
            r"in most cases",
        ),
    ),
    (
        RuleKind.WAIVED,
        (
            rf"(?:is|are|be)(?: |){_EN_NOT} "
            r"(?:required|necessary|mandatory|obliged|needed)",
            rf"do(?:es)?(?: |){_EN_NOT} (?:need|have to|require)",
            r"need(?: not|n't)",
            r"(?:no need|no obligation)",
            r"(?:nobody|no one) (?:needs|has) to",
            r"without (?:needing|having) to",
            r"waive\w*",
        ),
    ),
    (
        RuleKind.BAN,
        (
            r"cannot",
            r"can't",
            r"(?:can|must|shall|could) not",
            r"(?:mustn't|shan't|couldn't)",
            r"(?:no|none|nobody|no one|neither|nor|never)"
            rf"(?: [\w'-]+){{0,7}} {_EN_MAY}",
            rf"{_EN_MAY} (?:never|no longer)",
            rf"(?:is|are|be)(?: |){_EN_NOT} "
            r"(?:allowed|permitted|possible|authori[sz]ed)",
            rf"do(?:es)?(?: |){_EN_NOT} (?:allow|permit)",
            r"prohibit\w*",
            r"forbid\w*",
            r"bann?ed",
            r"bans?",
            r"barred",
            r"prevents?",
            r"impossible",
            r"illegal",
            r"unlawful",
        ),
    ),
    (RuleKind.MAY_NOT, (r"(?:may|might) not",)),
    (
        RuleKind.AT_MOST,
        (
            r"at most",
            r"up to",
            r"no (?:more|later|longer) than",
            r"(?:a )?maximum",
            r"limited to",
        ),
    ),
    (RuleKind.AT_LEAST, (r"at least", r"no less than", r"(?:a )?minimum")),
    (
        RuleKind.EXCEPTION,
        (r"unless", r"except\w*", r"save for", r"other than", r"apart from"),
    ),
    (RuleKind.EVEN_IF, (r"even (?:if|when)", r"although", r"even though", r"despite")),
    (RuleKind.AS_LONG, (r"while", r"until", r"during")),
    (
        RuleKind.CONDITION,
        (
            r"(?:as|so) long as",
            r"provided",
            r"whenever",
            r"in case of",
            r"in the event",
            r"subject to",
            r"depend\w*",
            r"if",
            r"when",
            r"should there be",
        ),
    ),
    (
        RuleKind.VOID,
        (
            r"void",
            r"null",
            r"invalid",
            r"unenforceable",
            rf"(?:is|are|be)(?: |){_EN_NOT} valid",
            r"(?:has|have) no effect",
        ),
    ),
    (
        RuleKind.LOSS,
        (r"los(?:e|es|t)", r"(?:left|is|are) without", r"no longer", r"stops? \w+ing"),
    ),
    (
        RuleKind.EXCLUDED,
        (r"exclud\w+", rf"do(?:es)?(?: |){_EN_NOT} (?:cover|include)"),
    ),
    (
        RuleKind.NEGATION,
        (
            r"not",
            r"\w+n't",
            r"no",
            r"never",
            r"without",
            r"nor",
            r"none",
            r"nobody",
            r"neither",
        ),
    ),
    (
        RuleKind.MUST,
        (
            r"must",
            r"(?:has|have|had) to",
            r"needs?",
            r"(?<!\bbe )requir(?:e|es|ed|ing)",
            r"shall",
            r"mandatory",
            r"compulsory",
            r"oblig\w+",
        ),
    ),
    (RuleKind.ADVICE, (r"should", r"recommend\w*", r"advis\w+")),
    (
        RuleKind.HEDGE,
        (
            rf"(?<!\bin )(?<!\bof )(?<!\ba ){_EN_MAY}",
            r"perhaps",
            r"maybe",
            r"possibl[ey]",
            r"(?:is|are) (?:allowed|permitted)",
            r"allows?",
            r"permits?",
        ),
    ),
    (RuleKind.ONLY, (r"only", r"solely", r"exclusively")),
)

ABSOLUTE_WORDS_EN: AbsoluteWords = (
    (
        AbsoluteKind.ALWAYS,
        (
            r"always",
            r"in (?:all|every|any) cases?",
            r"automatically",
            r"without exception",
        ),
    ),
    (
        AbsoluteKind.GUARANTEE,
        (
            r"(?<!\bthe )(?<!\ba )(?<!\bof )guarantees?",
            r"guaranteed",
            r"guaranteeing",
            r"ensur\w+",
            r"assures?",
            r"certainly",
        ),
    ),
    (AbsoluteKind.NEVER, (r"never", r"under no circumstances?")),
)

__all__ = ["ABSOLUTE_WORDS_EN", "RULE_WORDS_EN"]
