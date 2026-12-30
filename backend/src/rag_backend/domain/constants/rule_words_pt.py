"""The rule words of a Portuguese text, as patterns, in the order they are read."""

from __future__ import annotations

from rag_backend.domain.constants.rule_kinds import (
    AbsoluteKind,
    AbsoluteWords,
    RuleKind,
    RuleWords,
)

_PT_MAY = (
    r"(?:pode|podem|poder[áã]o?|possa|possam|podia|podiam|pôde|puderam"
    r"|puder|puderem|pudesse|pudessem)"
)
_PT_LOOK = (
    r"(?:confir[aáe]\w*|confer\w+|vej[ao]\w*|ver|verifi\w+|chec\w+|chequ\w+|saiba\w*|saber"
    r"|sabe|pergunt\w+|olh[ae]\w*|descubra\w*|descobrir|entend\w+"
    r"|observ\w+|repar[ae]\w*|not[ae]\w*|test[ae]\w*|avali[ae]\w*|identifi[cq]\w+|mostr\w+|indic\w+|diz|dizer|dizem|perceb\w+)"
)
_PT_WHERE = (
    r"(?: (?:(?:em|n[oa]s?|com|à|ao|aos|às)(?: [\w-]+){1,2}|antes(?: de [\w-]+)?|bem"
    r"|primeiro))?"
)
_PT_WHOSE = (
    r"(?:não|houver|haver|for|forem|tiver\w*|estiver\w*|quiser\w*|fizer\w*|puder\w*|der"
    r"|o|a|os|as|um|uma|ele|ela|eles|elas|você|ninguém|nenhum\w*|algum\w*|alguém"
    r"|ess[ea]s?|est[ea]s?|isso|isto|já|ainda|seus?|suas?|quem|nada|também|só"
    r"|há|houve|exist\w+|falta\w*|atras\w+|quer|tem|têm|está|estão|é|são|era|vier\w*"
    r"|pode|podem|precis\w+|necessári\w+|possível|cabível|previst\w+|aceit[oa]s?"
    r"|feit[oa]s?|\w{2,}[aiu]d[oa]s?|\w{2,}(?:ar|er|ir|arem|erem|irem)"
    r"|\w{2,}(?:asse|esse|isse|assem|essem|issem))"
)

RULE_WORDS_PT: RuleWords = (
    (
        RuleKind.NEUTRAL,
        (
            r"não (?:só|somente|apenas)\b(?=[^.!?;]*\b(?:mas|como|também)\b)",
            rf"{_PT_LOOK}{_PT_WHERE} se",
            r"interesse garantido",
            r"sem (?:demora|pressa|dúvida)",
        ),
    ),
    (
        RuleKind.SOMETIMES,
        (
            r"nem sempre",
            r"às vezes",
            r"em alguns casos",
            r"nem tod[oa]s?",
            r"nem tudo",
            r"não (?:\w+ )?tod[oa]s?",
        ),
    ),
    (RuleKind.SOME, (r"alguns", r"algumas", r"cert[oa]s")),
    (RuleKind.LIKELY, (r"provavelmente", r"prová(?:vel|veis)")),
    (
        RuleKind.RARELY,
        (r"raramente", r"rar[oa]s?", r"dificilmente", r"quase nunca", r"improváve\w+"),
    ),
    (
        RuleKind.USUAL,
        (
            r"usualmente",
            r"comumente",
            r"(?:em|a) princípio",
            r"tipicamente",
            r"(?:em|via de) regra",
            r"regra geral",
            r"em geral",
            r"muitas vezes",
            r"geralmente",
            r"normalmente",
            r"habitualmente",
            r"costum\w+",
            r"quase sempre",
            r"na maior(?:ia| parte)",
            r"tende[m]?",
        ),
    ),
    (RuleKind.MUST, (rf"não {_PT_MAY} deixar de",)),
    (
        RuleKind.WAIVED,
        (
            r"isent\w+",
            r"desobrig\w+",
            r"liberad[oa]s? d[eo]",
            r"desnecessári\w+",
            r"(?:não|nem) (?:\w+ )?precis\w+",
            r"(?:não|nem) (?:(?!pod)\w+ ){1,2}"
            r"(?:obrigad\w+|obrigatóri\w+|necessári\w+|precis\w+|exigid\w+)",
            r"(?:não|nem) t(?:em|êm|inha|inham|erá|erão|eria|eriam) (?:de|que)",
            r"não h[áa] (?:obrigação|necessidade)",
            r"não (?:se )?(?:exig\w+|requer\w*|obrig\w+)",
            r"ninguém (?:precis\w+|(?:é|será|era) obrigado)",
            r"dispens\w+",
            r"sem precisar",
        ),
    ),
    (
        RuleKind.BAN,
        (
            r"vet(?:a|am|ad[oa]s?)",
            r"interdit\w+",
            r"inadmissíve\w+",
            rf"não (?:(?:se|lhe|mais|a|o) )?{_PT_MAY}",
            rf"(?:ninguém|nem|nenhum\w*|nunca|jamais)(?: [\w-]+){{0,7}} {_PT_MAY}",
            rf"{_PT_MAY} (?:nunca|jamais)",
            r"(?:não|nem) (?:é|são|será|serão|está) (?:mais )?"
            r"(?:permitid\w+|possível|possíveis|admitid\w+|aceit\w+|lícit\w+|autorizad\w+)",
            r"não (?:se )?(?:permit\w+|admit\w+|autoriza\w*)",
            r"não dá para",
            r"pro[ií]b\w+",
            r"ved(?:a|am|ad[oa]s?|ação)",
            r"imped\w+",
            r"impossíve(?:l|is)",
            r"ilega(?:l|is)",
            r"ilícit\w+",
        ),
    ),
    (RuleKind.COULD_NOT, (r"não (?:se )?poderiam?",)),
    (RuleKind.MAY_NOT, (rf"{_PT_MAY} não",)),
    (
        RuleKind.AT_MOST,
        (
            r"no máximo",
            r"até (?:r\$ ?\d+|metade|o (?:limite|valor)|\d+|uma?)",
            r"até (?:dois|duas|três|quatro|cinco|seis|sete|oito|nove|dez)",
            r"não pass\w+ de",
            r"não mais (?:de|do|que)",
            r"não (?:ultrapass|exced)\w+",
            r"limitad\w+ a",
        ),
    ),
    (RuleKind.AT_LEAST, (r"no mínimo", r"(?:pelo|ao) menos", r"a partir de \d+")),
    (
        RuleKind.EXCEPTION,
        (
            r"salvo",
            r"exce(?:to|ção|ções|tua\w*)",
            r"a não ser",
            r"a menos que",
            r"ressalv\w+",
            r"(?:fora|menos) (?:quem|os|as|em|n[oa]s?|se)",
        ),
    ),
    (
        RuleKind.EVEN_IF,
        (r"mesmo (?:se|que|quando)", r"ainda que", r"embora", r"apesar de"),
    ),
    (RuleKind.AS_LONG, (r"enquanto", r"até que")),
    (
        RuleKind.CONDITION,
        (
            r"a depender",
            r"condicionad\w+",
            r"n[ao]s? hipóteses? (?:de|em)",
            r"mediante",
            r"(?:desde|contanto) que",
            r"sempre que",
            r"(?:em|no|nos) casos? de",
            r"depend\w+",
            r"havendo",
            r"(?:^|(?<=[.!?:;,(\n]))\s*se",
            rf"se(?= {_PT_WHOSE}\b)",
            r"(?:(?<=só )|(?<=somente )|(?<=apenas )|(?<=exceto )"
            r"|(?<=salvo ))se",
            r"(?<!\bo )(?<!\bum )(?<!\bao )(?<!\bdo )(?<!\bno )(?<!\bem )(?<!\bcada )"
            r"(?<!\besse )(?<!\beste )(?<!\bseu )(?<!\bnesse )(?<!\bneste )"
            r"caso(?! d[aeo]s?\b)",
            r"quando",
        ),
    ),
    (
        RuleKind.VOID,
        (
            r"nul[oa]s?",
            r"inválid\w+",
            r"ineficaz\w*",
            r"não val\w+",
            r"não t[eê]m (?:mais )?(?:validade|efeito|valor)",
            r"sem (?:validade|efeito|valor)",
        ),
    ),
    (
        RuleKind.LOSS,
        (
            r"perd(?:e|em|eu|eram|ia|iam|er|erá|erão|eria|eriam)",
            r"deix\w+ de",
            r"fic\w+ sem",
            r"não (?:\w+ ){1,2}mais",
        ),
    ),
    (
        RuleKind.EXCLUDED,
        (
            r"exclu[ií]\w*",
            r"não (?:cobr(?:e|em|ia|irá|iria)|inclu\w+|entr(?:a|am|ará|aria))",
        ),
    ),
    (
        RuleKind.NEGATION,
        (
            r"não",
            r"nem",
            r"sem",
            r"nunca",
            r"jamais",
            r"nenhum\w*",
            r"ninguém",
            r"(?:falta|ausência) de",
        ),
    ),
    (
        RuleKind.MUST,
        (
            r"indispensáve\w+",
            r"imprescindíve\w+",
            r"compulsóri\w+",
            r"incumbe",
            r"dev(?:e|em|erá|erão|ia|iam|a|am|er)",
            r"precis(?!ão|ões)\w+",
            r"(?:é|são|era|eram|será|serão|seria|seja|sejam) "
            r"(?:necessári\w+|exigid\w+)",
            r"t(?:em|êm|inha|inham|erá|erão|eria|eriam|enha|enham|iver) (?:de|que)",
            r"obrig\w+",
            r"exig(?:e|em|iu|iram|ia|iam|irá|irão|iria|iriam)",
            r"exij(?:a|am)",
            r"requer\w*",
            r"cab(?:e|ia|erá) (?:a|ao|aos|à|às)",
        ),
    ),
    (RuleKind.ADVICE, (r"deveriam?", r"convém", r"recomend\w+", r"é (?:bom|melhor)")),
    (
        RuleKind.HEDGE,
        (
            r"eventual\w*",
            r"capaz(?:es)? de",
            _PT_MAY,
            r"poder",
            r"(?:é|são|seja) permitid\w+",
            r"possíve(?:l|is)",
            r"possivelmente",
            r"dá para",
        ),
    ),
    (RuleKind.ENABLES, (r"permit(?:e|em|ia|iu|irá|iria)",)),
    (RuleKind.COULD, (r"poderiam?", r"talvez")),
    (
        RuleKind.ONLY,
        (
            r"só",
            r"somente",
            r"apenas",
            r"unicamente",
            r"exclusiv\w+",
            r"(?:um|uma) únic[oa]",
        ),
    ),
)

ABSOLUTE_WORDS_PT: AbsoluteWords = (
    (
        AbsoluteKind.ALWAYS,
        (
            r"invariavelmente",
            r"toda vez(?! que)",
            r"todas as vezes(?! que)",
            r"sempre(?! que)",
            r"em (?:todos os casos|todo caso|qualquer caso|qualquer situação)",
            r"automaticamente",
            r"sem exceção",
        ),
    ),
    (
        AbsoluteKind.GUARANTEE,
        (
            r"certamente",
            r"seguramente",
            r"garant\w+",
            r"assegur\w+",
            r"com certeza",
        ),
    ),
    (AbsoluteKind.NEVER, (r"nunca", r"jamais", r"em nenhum(?:a)? (?:caso|hipótese)")),
)
DOUBLE_NEGATION_PT = r"(\bnão\b[^.!?;:,\n]*?)\b(?:nenhum\w*|ninguém)\b"

__all__ = ["ABSOLUTE_WORDS_PT", "DOUBLE_NEGATION_PT", "RULE_WORDS_PT"]
