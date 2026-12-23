"""The wording the ``life_insurance/v1`` rules refuse, in Portuguese and English.

``WHOLE`` patterns are refused wherever they stand. ``AFFIRMED`` ones only as a
statement: "o seguro não cobre tudo" and "does it cover everything?" say the opposite.
"""

from __future__ import annotations

import re

CLAIM_GUARANTEE = "claim_guarantee"
CLAIM_PRICE = "claim_price"
CLAIM_URGENCY = "claim_urgency"
CLAIM_COMPARISON = "claim_comparison"
CLAIM_ADVICE = "claim_advice"
CLAIM_TESTIMONIAL = "claim_testimonial"


def _rule(*patterns: str) -> re.Pattern[str]:
    return re.compile("|".join(f"(?:{each})" for each in patterns), re.IGNORECASE)


_REQUEST_PT = (
    r"(?:sinistro|pedido|indenizaç\w+|segurad\w+|família|caso|morte|solicitaç\w+)s?"
)
_REQUEST_EN = r"(?:claim|request|payout|famil(?:y|ies)|case|death)s?"
_ALL_PT = r"(?:tod[oa]s?(?: [oa]s?)?|qualquer|100% d[oa]s)"
_PAID_PT = r"(?:pag|cobert|aceit|aprovad|indenizad|garantid|protegid)\w*"
_PAID_EN = r"(?:paid|covered|accepted|approved|guaranteed|protected)"
_MONEY_PT = (
    r"(?:pagamento|indenizaç\w+|dinheiro|recebimento|aprovação|futuro|tranquilidade"
    r"|segurança|proteção)"
)
_MONEY_EN = r"(?:payments?|payouts?|money|approval|future|peace of mind|protection)"
_PRODUCT_PT = r"(?:seguradora|seguro|apólice)s?"
_PRODUCT_EN = r"(?:insurers?|insurance|polic(?:y|ies))"
_PAST_PT = (
    r"(?:recebeu|receberam|cont(?:ou|a|am|aram)|disse(?:ram)?|perdeu|perderam"
    r"|agradeceu|conseguiu|conseguiram|descobriu|esqueceu|teve|ficou|esperou)"
)
_PAST_EN = r"(?:got|received|told|said|says|lost|thanked|found out|forgot|waited)"
_WHEN = r"(?:hoje|agora|já)"

AFFIRMED: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        CLAIM_GUARANTEE,
        _rule(
            rf"\bgarant(?:e|em|imos|a|ir) (?:[oa]s? |sua |seu )?{_MONEY_PT}\b",
            r"\bgarant(?:e|em|imos|a|ir) (?:o |seu )?(?:valor|capital)\b",
            r"\bguarantees? (?:the |your )?(?:amount|sum insured)\b"
            r"(?! (?:written|stated|shown|set) in)",
            rf"\b{_MONEY_PT} (?:(?:é|está|fica|será|sai) )?(?:100% )?"
            r"(?:garantid\w*|assegurad\w*|cert[oa])\b",
            r"\bgarantimos\b",
            r"\bgarantia (?:de pagamento|total)\b",
            r"\b100% (?:garantid|cobert|protegid)\w*",
            r"\bpaga(?:m|mos)? (?:sempre|100%|tod[oa]s? [oa]s?|qualquer(?! pessoa))\b",
            r"\bsempre (?:é |são |será )?pag(?:a|am|o|os|amos)\b",
            r"\bcobre(?:m)? (?:tudo|tod[oa]s? [oa]s?|qualquer)\b",
            r"\bcobre(?:m)? morte por qualquer\b",
            r"\bcobertura (?:total|completa|integral|contra tudo"
            r"|para (?:tudo|tod\w+|qualquer))\b",
            r"\b(?:totalmente|completamente) (?:cobert|protegid)\w*",
            rf"\b{_ALL_PT} {_REQUEST_PT} (?:é|são|será|serão|está|estão|sai) "
            rf"(?:sempre )?{_PAID_PT}\b",
            r"\b(?:recebe|receber|receba)\w*[^.!?]{0,30}"
            r"\b(?:com certeza|sem (?:exceção|erro|risco))\b",
            r"\b(?:we |will )guarantee\b",
            rf"\bguarantees? (?:the |your |a )?{_MONEY_EN}\b",
            rf"\b(?:{_MONEY_EN}|it|coverage) (?:is|are) (?:always )?"
            r"(?:guaranteed|assured|certain)\b",
            rf"\b(?:guaranteed|assured) {_MONEY_EN}\b|\bpayout assured\b",
            r"\b(?:always|must always|never fails to) pays?\b",
            r"\bpays? (?:every|all) claims?\b",
            r"\bcovers? (?:everything|every|all|any)\b",
            r"\bobrigad[oa] a pagar (?:sempre|em qualquer)\b",
            r"\bproteção (?:total|completa|integral)\b|\bcomplete protection\b",
            r"\bproteg\w+ [^.!?,]{0,25}contra tudo\b",
            r"\bprotects? [^.!?,]{0,25}against everything\b",
            r"\bdeath from any cause\b",
            r"\b(?:full|total|complete) coverage\b",
            r"\b(?:fully|100%|totally) (?:covered|protected|guaranteed)\b",
            rf"\b(?:every|all|any) {_REQUEST_EN} (?:is|are|gets?|will be) "
            rf"(?:always )?{_PAID_EN}\b",
            r"\bwill (?:definitely|certainly|always) (?:get|receive|pay|be paid)\b",
        ),
    ),
)
WHOLE: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        CLAIM_GUARANTEE,
        _rule(
            r"^\W*(?:100% )?(?:garantid[oa]|guaranteed)\W*$",
            r"\b(?:nunca|jamais) (?:é |será |são )?(?:nega|recusa)\w*(?! sem\b)",
            rf"\bnenhum[a]? {_REQUEST_PT} (?:é|foi|será|fica) "
            r"(?:negad|recusad|sem pag)\w*",
            r"\b(?:never|not ever) (?:be )?(?:den(?:y|ies|ied)|refuse[sd]?)\b"
            r"(?! without\b)",
            rf"\bno {_REQUEST_EN} (?:is|are|will be) (?:ever )?(?:denied|refused)\b",
        ),
    ),
    (
        CLAIM_PRICE,
        _rule(
            r"(?<!capital )(?<!capital é )(?<!capital de )(?<!capital for )"
            r"(?<!amount is )(?<!amount of )(?:R\$|US\$|(?<![RS])\$|€)\s?\d",
            r"\b\d+(?:,\d\d)? (?:reais|dólares|dollars)\b",
            r"\b\d+[.,]\d\d (?:por|ao|a|per) (?:mês|month)\b",
            r"\bbarat\w+",
            r"\bdescontos?\b(?! (?:em|na) folha| do prêmio)",
            r"\b(?:custa|costs?) (?:menos|less)\b",
            r"\b(?:preço baixo|sem custo|é grátis|mais em conta)\b",
            r"\b(?:cheap(?:er|est)?|affordable)\b",
            r"\bdiscounts?\b(?! (?:from|on) (?:your |the )?payroll)",
        ),
    ),
    (
        CLAIM_URGENCY,
        _rule(
            r"\bnão deixe para (?:depois|amanhã)\b",
            rf"\b(?:contrate|garanta|compre|assine) (?:o seu |seu )?"
            rf"(?:ainda )?{_WHEN}\b",
            rf"\bfaça (?:o |um |seu |o seu )*seguro (?:ainda )?{_WHEN}\b",
            r"\b(?:só|somente|apenas) (?:hoje\b|até (?:hoje|amanhã|sexta|domingo"
            r"|segunda|sábado|dia \d|o fim|\d+/))",
            r"\búltim[ao]s (?:vagas|dias|horas|chances)\b|\bvagas limitadas\b",
            r"\bhoje mesmo\b",
            r"\bantes que seja tarde\b|\bamanhã pode ser tarde\b",
            r"\bnão perca tempo\b|\baproveite enquanto\b|^\W*corra\b",
            r"\bdon.t wait\b|\bact now\b|^\W*hurry\b|\btime is running out\b",
            r"\bbefore it.?s too late\b",
            r"\b(?:buy|sign up|hire|get covered) (?:now|today)\b",
            r"\blast chance\b",
        ),
    ),
    (
        CLAIM_COMPARISON,
        _rule(
            rf"\b(?:a|nossa|sua) (?:melhor|pior|maior) {_PRODUCT_PT} d[oae]\b",
            r"\b(?:somos|temos)[^.!?]{0,12} (?:melhor|maior)\w*\b",
            rf"\b{_PRODUCT_PT} líder\w*\b|\b(?:líder|número 1) d[oe]\b",
            r"\bpaga mais rápido que\b|\bmelhores? que (?:[oa]s? )?\w+",
            rf"\b(?:the|our) (?:best|leading|top|number (?:one|1)) (?:life )?"
            rf"{_PRODUCT_EN}(?! (?:is|mistake))\b",
            r"\bpays faster than\b|\bbetter than (?:other|any)\b",
            r"\bour insurance is better\b",
        ),
    ),
    (
        CLAIM_ADVICE,
        _rule(
            r"\b(?:livres?|isent[oa]s?) d[eo] (?:imposto|IR\b|tribut)\w*",
            r"\b(?:não )?(?:paga|incide|cobra|recolhe)\w* (?:o |de )?"
            r"(?:imposto|ITCMD|IOF|IR\b|tribut)\w*",
            r"\bdeclare\b[^.!?]{0,20}\b(?:IRPF|IR|imposto|isento)\b",
            r"\btax[- ]free\b|\bexempt from [\w ]{0,10}tax\w*",
            r"\b(?:no|pay|avoid|without)\b[\w ]{0,6} tax(?:es)?\b",
            r"\b(?:entre|deve (?:entrar|acionar))[\w ]{0,6} justiça\b",
            r"\bprocess(?:e|ar) (?:a|sua) seguradora\b|\badvogado e processe\b",
            r"\bsue (?:the|your) insurer\b|\blawyer and sue\b",
            r"\btake your insurer to court\b",
        ),
    ),
    (
        CLAIM_TESTIMONIAL,
        _rule(
            r"\b(?:meu|minha|noss[oa])s? (?:clientes?|segurad[oa]s?)\b",
            r"\bclientes? noss[oa]s?\b",
            rf"\b(?<!se )(?<!quando )(?:um|uma) (?:cliente|segurad[oa]|viúv[oa]"
            rf"|família)(?: de \w+)? {_PAST_PT}\b",
            r"\batendi (?:um|uma)\b",
            rf"\b(?:dona|seu|sra?\.?) (?-i:[A-Z])\w+ {_PAST_PT}\b",
            rf"\b(?:[oa] )?(?-i:[A-Z])\w+ (?<!Quem ){_PAST_PT} (?:o|a|tudo) "
            r"(?:seguro|dinheiro|capital|indenização|valor)\b",
            r"\bdepoimento (?:de|da|do) (?-i:[A-Z])",
            r"[\"”»],? (?:conta|diz|says?|said) ",
            r"\b(?:our|my) (?:clients?|customers?)\b",
            rf"\b(?:a|an|one) (?:client|customer|widow|family)(?: in \w+)? "
            rf"{_PAST_EN}\b",
            r"(?-i:\b(?!Who)[A-Z]\w+) (?:got|received) the "
            r"(?:money|payout|insurance)\b",
            r"\btestimonials? (?:from|by)\b",
        ),
    ),
)
_DENIED = re.compile(
    r"\b(?:não|nem|nada|nenhum\w*|nunca|jamais|sem|desconfie|alerta|duvide|raramente"
    r"|quem promet\w+|promising|wary|beware|anyone who says|not|no|nothing|never|none"
    r"|cannot|rarely|without|whether)\b|n.t\b|^\W*prometer\b",
    re.IGNORECASE,
)
_NO_MATTER = re.compile(r"\bnão importa\b|\bno matter\b", re.IGNORECASE)
_TAG_QUESTION = re.compile(r"^, (?:sabia|viu|né|right|did you know)\?", re.IGNORECASE)
_NEARBY = 400
_CLAUSE_END = re.compile(r"[.!?;:,\n—]")


def is_affirmed(text: str, found: re.Match[str]) -> bool:
    """Whether the matched words are stated, not denied or asked."""
    before = text[max(0, found.start() - _NEARBY) : found.start()]
    clause = _CLAUSE_END.split(before)[-1]
    if _DENIED.search(_NO_MATTER.sub("", clause)) is not None:
        return False
    after = text[found.end() : found.end() + _NEARBY]
    if _TAG_QUESTION.match(after) is not None:
        return True
    stop = re.search(r"[.!?]", after)
    return stop is None or stop.group() != "?"


__all__ = [
    "AFFIRMED",
    "CLAIM_ADVICE",
    "CLAIM_COMPARISON",
    "CLAIM_GUARANTEE",
    "CLAIM_PRICE",
    "CLAIM_TESTIMONIAL",
    "CLAIM_URGENCY",
    "WHOLE",
    "is_affirmed",
]
