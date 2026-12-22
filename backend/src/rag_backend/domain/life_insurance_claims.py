"""What a life insurance slide may not say, and whether its source backs it.

Deterministic: the same words give the same findings, whatever a model scored. A
finding names the rule, so a reviewer sees what to change.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

CLAIM_GUARANTEE = "claim_guarantee"
CLAIM_PRICE = "claim_price"
CLAIM_URGENCY = "claim_urgency"
CLAIM_COMPARISON = "claim_comparison"
CLAIM_ADVICE = "claim_advice"
CLAIM_TESTIMONIAL = "claim_testimonial"
CLAIM_STATISTIC = "claim_statistic_unsourced"
CLAIM_ARTICLE = "claim_article_not_in_source"
CLAIM_FORBIDDEN_PHRASE = "claim_forbidden_phrase"


@dataclass(frozen=True)
class SlideClaims:
    """The words of one slide in one language, and the source it names."""

    texts: tuple[str, ...]
    citation_label: str = ""
    source_id: str = ""


@dataclass(frozen=True)
class ClaimFinding:
    """A rule that failed and the words that broke it."""

    code: str
    excerpt: str


def _rule(*patterns: str) -> re.Pattern[str]:
    return re.compile("|".join(f"(?:{each})" for each in patterns), re.IGNORECASE)


_NOT_DENIED = r"(?<!não )(?<!nem )(?<!nunca )(?<!not )(?<!never )(?<!no )"
_PRODUCT_PT = r"(?:seguradora|seguro|apólice)s?"
_PRODUCT_EN = r"(?:insurer|insurance|policy|policies)"
_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        CLAIM_GUARANTEE,
        _rule(
            rf"\b{_NOT_DENIED}garant(?:e|em|imos|ido|ida|idos|idas)\b",
            rf"\b{_NOT_DENIED}guarante(?:e|es|ed)\b",
            r"\bpaga(?:m|mos)? (?:sempre|tod[oa]s?)\b",
            r"\bsempre (?:é |são )?pag(?:a|am|o|os|amos)\b",
            r"\b(?:nunca|jamais) (?:nega|recusa)\w*",
            r"\bcobre(?:m)? (?:tudo|tod[oa]s?|qualquer)\b",
            r"\bcobertura (?:total|completa)\b",
            r"\b(?:always|never fails to) pays?\b",
            r"\bpays? (?:every|all) claims?\b",
            r"\bnever (?:den(?:y|ies)|refuses?)\b",
            r"\bcovers? (?:everything|every|all|any)\b",
            r"\b(?:full|total|complete) coverage\b",
        ),
    ),
    (
        CLAIM_PRICE,
        _rule(
            r"(?:R\$|US\$|\$|€)\s?\d",
            r"\b\d+ (?:reais|dólares|dollars)\b",
            r"\bbarat\w+",
            r"\bdescontos?\b",
            r"\b(?:cheap(?:er|est)?|discounts?|affordable)\b",
        ),
    ),
    (
        CLAIM_URGENCY,
        _rule(
            r"\bnão deixe para (?:depois|amanhã)\b",
            r"\b(?:contrate|faça|garanta|compre|assine) (?:já|agora|hoje)\b",
            r"\b(?:só|somente|apenas) (?:hoje|até)\b",
            r"\búltim[ao]s (?:vagas|dias|horas|chances)\b",
            r"\bantes que seja tarde\b",
            r"\bdon.t wait\b",
            r"\bbefore it.?s too late\b",
            r"\b(?:buy|sign up|hire) (?:now|today)\b",
            r"\blast chance\b",
        ),
    ),
    (
        CLAIM_COMPARISON,
        _rule(
            rf"\b(?:melhor|pior|maior|líder)\w* (?:\w+ )?{_PRODUCT_PT}\b",
            rf"\b{_PRODUCT_PT} (?:é |são )?(?:melhor|pior)\w*\b",
            rf"\b(?:best|worst|leading|top) (?:\w+ )?{_PRODUCT_EN}\b",
            r"\bbetter than (?:other|any)\b",
        ),
    ),
    (
        CLAIM_ADVICE,
        _rule(
            r"\b(?:imposto|ITCMD|IOF|tribut\w+)\b",
            r"\b(?:tax|taxes|tax-free|taxable)\b",
            r"\b(?:entre|entrar) na justiça\b",
            r"\bprocess(?:e|ar) (?:a|sua) seguradora\b",
            r"\bsue (?:the|your) insurer\b",
        ),
    ),
    (
        CLAIM_TESTIMONIAL,
        _rule(
            r"\b(?:meu|minha|noss[oa]|um|uma) (?:cliente|segurad[oa])\b",
            r"\bclientes? (?:\w+ )?(?:cont(?:a|ou|am|aram)|diss\w+|receb\w+)\b",
            r"\bdepoimentos?\b",
            r"\b(?:our|a|my) (?:client|customer)s?\b",
            r"\btestimonials?\b",
        ),
    ),
)
_STATISTIC = re.compile(
    r"\d+(?:[.,]\d+)?\s?%"
    r"|\b\d+ (?:em|de) cada \d+\b"
    r"|\b\d+ (?:in|out of) (?:every )?\d+\b"
    r"|\b\d+(?:[.,]\d+)? (?:mil|[mb]ilh(?:ão|ões)|thousand|million|billion)\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_CITED_ARTICLES = re.compile(
    r"\b(?:arts?\.?|artigos?|articles?)\s*(\d+(?:-[A-Z])?(?:\s*(?:,|e|a|and|to)\s*\d+(?:-[A-Z])?)*)",
    re.IGNORECASE,
)
_ONE_ARTICLE = re.compile(r"\d+(?:-[A-Z])?", re.IGNORECASE)
_ARTICLE_START = re.compile(r"^(?=Art\. \d)", re.MULTILINE)
_ARTICLE_NUMBER = re.compile(r"Art\. (\d+(?:-[A-Z])?)")
_PASSAGE_MAX_CHARS = 2_000
_LAW = re.compile(r"\b\d{1,3}(?:\.\d{3})+/\d{4}\b|\b\d{4,6}/\d{4}\b")


def _statistics(text: str, source: str) -> list[ClaimFinding]:
    """The figures of ``text`` that the source does not hold."""
    held = set(_NUMBER.findall(source))
    return [
        ClaimFinding(CLAIM_STATISTIC, found.group())
        for found in _STATISTIC.finditer(text)
        if not set(_NUMBER.findall(found.group())) <= held
    ]


def _has_article(number: str, source: str) -> bool:
    pattern = rf"\b(?:arts?\.?|artigos?)\s*{re.escape(number)}(?![\w-]*\d)"
    return re.search(pattern, source, re.IGNORECASE) is not None


def _references(text: str, source: str) -> list[ClaimFinding]:
    """The articles and laws ``text`` names that the source does not hold."""
    found = [
        ClaimFinding(CLAIM_ARTICLE, f"art. {number.group()}")
        for group in _CITED_ARTICLES.finditer(text)
        for number in _ONE_ARTICLE.finditer(group.group(1))
        if not _has_article(number.group(), source)
    ]
    digits = source.replace(".", "")
    found.extend(
        ClaimFinding(CLAIM_ARTICLE, law.group())
        for law in _LAW.finditer(text)
        if law.group().replace(".", "").split("/")[0] not in digits
    )
    return found


def claim_findings(
    slide: SlideClaims, sources: Mapping[str, str], forbidden: Sequence[str] = ()
) -> list[ClaimFinding]:
    """Every rule the slide breaks, once per rule and words.

    ``sources`` are the stored source texts by id. A figure or an article is looked up
    in the source the slide names, or in none when it names none.
    """
    source = sources.get(slide.source_id, "")
    found = _references(slide.citation_label, source)
    for text in slide.texts:
        plain = " ".join(re.sub(r"<[^>]+>", "", text).split())
        found.extend(
            ClaimFinding(code, match.group())
            for code, pattern in _RULES
            for match in pattern.finditer(plain)
        )
        lowered = plain.casefold()
        found.extend(
            ClaimFinding(CLAIM_FORBIDDEN_PHRASE, phrase)
            for phrase in forbidden
            if phrase.casefold() in lowered
        )
        found.extend(_statistics(plain, source))
        found.extend(_references(plain, source))
    return list(dict.fromkeys(found))


def cited_passage(label: str, source: str) -> str:
    """The articles of ``source`` that ``label`` names, or the start of the source."""
    numbers = {
        number.group()
        for group in _CITED_ARTICLES.finditer(label)
        for number in _ONE_ARTICLE.finditer(group.group(1))
    }
    articles = [
        article.strip()
        for article in _ARTICLE_START.split(source)
        if (opening := _ARTICLE_NUMBER.match(article)) is not None
        and opening.group(1) in numbers
    ]
    return ("\n".join(articles) or source)[:_PASSAGE_MAX_CHARS]


__all__ = [
    "CLAIM_ADVICE",
    "CLAIM_ARTICLE",
    "CLAIM_COMPARISON",
    "CLAIM_FORBIDDEN_PHRASE",
    "CLAIM_GUARANTEE",
    "CLAIM_PRICE",
    "CLAIM_STATISTIC",
    "CLAIM_TESTIMONIAL",
    "CLAIM_URGENCY",
    "ClaimFinding",
    "SlideClaims",
    "cited_passage",
    "claim_findings",
]
