"""The rule words of an English text, as patterns, in the order they are read."""

from __future__ import annotations

from rag_backend.domain.constants.rule_kinds import (
    AbsoluteKind,
    AbsoluteWords,
    RuleKind,
    RuleWords,
)

_EN_MAY = r"(?:may|can)"
_EN_LOOK = (
    r"(?:check|see|know|ask|find out|verify|confirm|look|tell|learn|understand"
    r"|show|identif|say|note|notice|watch|observe|test|find)\w*"
)

_EN_WHERE = r"(?: (?:with|in|on|at)(?: [\w'-]+){1,2})?"

RULE_WORDS_EN: RuleWords = (
    (
        RuleKind.NEUTRAL,
        (
            r"not (?:only|just)\b(?=[^.!?;]*\b(?:but|also)\b)",
            rf"{_EN_LOOK}{_EN_WHERE} if",
            r"ask\w* (?:the|your) [\w'-]+ if",
            r"guaranteed (?:interest|sum)",
            r"without delay",
            r"no doubt",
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
    (RuleKind.SOME, (r"some", r"a few")),
    (RuleKind.LIKELY, (r"likely", r"probabl[ey]")),
    (
        RuleKind.RARELY,
        (r"unlikely", r"rarely", r"rare", r"hardly", r"seldom", r"almost never"),
    ),
    (
        RuleKind.USUAL,
        (
            r"commonly",
            r"in principle",
            r"mostly",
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
            r"unnecessary",
            r"exempt\w*",
            r"(?:released|relieved|excused|free) from",
            r"(?:not|\w+n't) (?:need\w*|ha(?:s|ve) to|requir\w+|necessary)",
            r"(?:not|\w+n't) (?:mandatory|obliged|obligatory|compulsory)",
            r"needn't",
            r"(?:no need|no obligation)",
            r"(?:nobody|no one) (?:needs|has) to",
            r"without (?:needing|having) to",
            r"waive\w*",
        ),
    ),
    (
        RuleKind.BAN,
        (
            r"disallow\w*",
            r"outlaw\w*",
            r"inadmissible",
            r"preclud\w+",
            r"cannot",
            r"can't",
            r"(?:can|must|shall) not",
            r"(?:mustn't|shan't)",
            r"(?:no|none|nobody|no one|neither|nor|never)"
            rf"(?: [\w'-]+){{0,7}} {_EN_MAY}",
            rf"{_EN_MAY} (?:never|no longer)",
            r"(?:not|\w+n't) (?:allow\w*|permit\w*|possible|authori[sz]ed)",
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
    (RuleKind.COULD_NOT, (r"(?:might|could) not", r"(?:mightn't|couldn't)")),
    (RuleKind.MAY_NOT, (r"may not",)),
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
    (RuleKind.AS_LONG, (r"while", r"until")),
    (
        RuleKind.CONDITION,
        (
            r"on condition",
            r"conditional\w*",
            r"assuming",
            r"providing",
            r"(?:as|so) long as",
            r"provided(?! (?:by|for|in)\b)",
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
            r"(?:not|\w+n't) valid",
            r"(?:has|have) no effect",
        ),
    ),
    (
        RuleKind.LOSS,
        (r"los(?:e|es|t)", r"(?:left|is|are) without", r"no longer", r"stops? \w+ing"),
    ),
    (
        RuleKind.EXCLUDED,
        (r"exclud\w+", r"(?:not|\w+n't) (?:cover\w*|includ\w*)"),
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
            r"essential",
            r"indispensable",
            r"bound to",
            r"dut(?:y|ies)",
            r"must",
            r"(?:has|have|had|having|got) to",
            r"need(?:s|ed)?",
            r"(?<!\bbe )requir(?:e|es|ed|ing)",
            r"shall",
            r"(?:is|are|be) necessary",
            r"mandatory",
            r"compulsory",
            r"oblig\w+",
        ),
    ),
    (
        RuleKind.ADVICE,
        (r"should", r"ought to", r"supposed to", r"recommend\w*", r"advis\w+"),
    ),
    (
        RuleKind.HEDGE,
        (
            r"able to",
            r"potential\w*",
            rf"(?<!\bin )(?<!\bof )(?<!\ba ){_EN_MAY}",
            r"possibl[ey]",
            r"(?:allowed|permitted)",
        ),
    ),
    (RuleKind.ENABLES, (r"allows?", r"permits?")),
    (RuleKind.COULD, (r"might", r"could", r"perhaps", r"maybe")),
    (RuleKind.ONLY, (r"only", r"solely", r"exclusively")),
)

ABSOLUTE_WORDS_EN: AbsoluteWords = (
    (
        AbsoluteKind.ALWAYS,
        (
            r"invariably",
            r"every time",
            r"at all times",
            r"without fail",
            r"always",
            r"in (?:all|every|any) cases?",
            r"automatically",
            r"without exception",
        ),
    ),
    (
        AbsoluteKind.GUARANTEE,
        (
            r"definitely",
            r"surely",
            r"for sure",
            r"guarant(?:ee|or|y)\w*",
            r"ensur\w+",
            r"assures?",
            r"certainly",
        ),
    ),
    (AbsoluteKind.NEVER, (r"never", r"under no circumstances?")),
)

__all__ = ["ABSOLUTE_WORDS_EN", "RULE_WORDS_EN"]
