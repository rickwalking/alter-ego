"""What a life insurance slide may not say, and whether its source backs it.

Deterministic: the same words give the same findings, whatever a model scored. A
finding names the rule, so a reviewer sees what to change. It is a filter for known
wording, not a legal review.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rag_backend.domain.claim_figures import in_digits, unsupported_figures
from rag_backend.domain.claim_patterns import AFFIRMED, WHOLE, is_affirmed

CLAIM_STATISTIC = "claim_statistic_unsourced"
CLAIM_ARTICLE = "claim_article_not_in_source"
CLAIM_LAW_UNSOURCED = "claim_law_unsourced"
CLAIM_FORBIDDEN_PHRASE = "claim_forbidden_phrase"

_PASSAGE_MAX_CHARS = 6_000
_SOURCE_START_CHARS = 2_000
_NUMBER = r"\d+(?:\.\d{3})?(?:-[A-Z]\b)?"
_CITED_ARTICLES = re.compile(
    rf"\b(?:arts?\.?|artigos?|articles?)\s*({_NUMBER}(?:\s*(?:,|e|a|and|to)\s*{_NUMBER})*)",
    re.IGNORECASE,
)
_ONE_ARTICLE = re.compile(_NUMBER, re.IGNORECASE)
_ARTICLE_START = re.compile(r"^(?=Art\. \d)", re.MULTILINE)
_ARTICLE_NUMBER = re.compile(r"Art\. (\d+(?:\.\d{3})?(?:-[A-Z])?)")
_LAW = re.compile(r"\b\d{1,3}(?:[.,]\d{3})+/\d{4}\b|\b\d{4,6}/\d{4}\b")
_LAW_NUMBER = re.compile(r"\blei\b[^\n]{0,20}\d", re.IGNORECASE)
_CODE = re.compile(r"\bcódigo (?:d[eo]s? )?\w+|\b(?:CDC|CC)\b", re.IGNORECASE)
_STATES_LAW = re.compile(
    r"\b(?:a|na|pela|da|por|em)\s+lei\b|\blei\s+(?:n[ºo°.]|\d)|\bart(?:igo|\.)\s*\d[\d.]*\b"
    r"(?!\s+d(?:a|esta|essa|e\s+sua|a\s+sua)\s+apólice)"
    r"|\bcódigo\s+(?:civil|de\s+defesa|d[eo]s?\s+seguros?)\b|\blegalmente\b",
    re.IGNORECASE,
)
_LAW_OF_CODE = {
    "código civil": "10406",
    "cc": "10406",
    "código de defesa": "8078",
    "cdc": "8078",
    "código de seguros": "15040",
    "código dos seguros": "15040",
}
_TAG = re.compile(r"<[^>]+>")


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


def _named_articles(text: str) -> list[str]:
    return [
        number.group()
        for group in _CITED_ARTICLES.finditer(text)
        for number in _ONE_ARTICLE.finditer(group.group(1))
    ]


def _articles(source: str) -> dict[str, str]:
    """The articles a law's text holds, by number; empty for any other text."""
    parts = [part.strip() for part in _ARTICLE_START.split(source)]
    return {
        opening.group(1): part
        for part in parts
        if (opening := _ARTICLE_NUMBER.match(part)) is not None
    }


def missing_articles(label: str, source: str) -> list[str]:
    """The articles ``label`` names that ``source`` does not hold.

    In a law only an article's own text counts: a mention inside another article does
    not. Any other source holds the articles it mentions.
    """
    held = set(_articles(source)) or set(_named_articles(source))
    return [number for number in _named_articles(label) if number not in held]


def _wrong_law(label: str, source: str) -> list[str]:
    """The law ``label`` cites, when ``source`` is the text of another one.

    A law's title stands before its first article; the laws its articles mention are
    not it. A text without a title contradicts no label.
    """
    if not _articles(source):
        return _missing_laws(label, source)
    title = _ARTICLE_START.split(source)[0]
    if _LAW_NUMBER.search(title) is None and _CODE.search(title) is None:
        return []
    codes = [
        code.group()
        for code in _CODE.finditer(label)
        if not _names_code(title.casefold(), code.group().casefold())
    ]
    return [*codes, *_missing_laws(label, title)]


def _names_code(title: str, code: str) -> bool:
    number = _LAW_OF_CODE.get(code)
    return code in title or (number is not None and number in title.replace(".", ""))


def _missing_laws(text: str, source: str) -> list[str]:
    digits = source.replace(".", "")
    return [
        law.group()
        for law in _LAW.finditer(text)
        if re.sub(r"[.,]", "", law.group()).split("/")[0] not in digits
    ]


def citation_holds(label: str, source: str) -> bool:
    """Whether ``source`` holds every article and law ``label`` names."""
    return not missing_articles(label, source) and not _wrong_law(label, source)


def _unknown_references(text: str, everything: str) -> list[ClaimFinding]:
    """The articles and laws in a slide's own words that no stored source mentions."""
    mentioned = set(_named_articles(everything))
    unknown = [
        f"art. {number}" for number in _named_articles(text) if number not in mentioned
    ]
    return [
        ClaimFinding(CLAIM_ARTICLE, each)
        for each in [*unknown, *_missing_laws(text, everything)]
    ]


def _wrong_citation(label: str, source: str) -> list[ClaimFinding]:
    """The articles and laws the slide cites that its source does not hold."""
    missing = [f"art. {number}" for number in missing_articles(label, source)]
    return [
        ClaimFinding(CLAIM_ARTICLE, each)
        for each in [*missing, *_wrong_law(label, source)]
    ]


def law_without_source(slide: SlideClaims) -> ClaimFinding | None:
    """The first words that say what a law says on a slide that names no source."""
    if slide.citation_label:
        return None
    for text in slide.texts:
        found = _STATES_LAW.search(" ".join(_TAG.sub("", text).split()))
        if found:
            return ClaimFinding(CLAIM_LAW_UNSOURCED, found.group())
    return None


def _wording(text: str) -> list[ClaimFinding]:
    """The refused wording of ``text``, with number words read as figures."""
    plain = in_digits(text)
    whole = [
        ClaimFinding(code, found.group().strip())
        for code, pattern in WHOLE
        for found in pattern.finditer(plain)
    ]
    affirmed = [
        ClaimFinding(code, found.group().strip())
        for code, pattern in AFFIRMED
        for found in pattern.finditer(plain)
        if is_affirmed(plain, found)
    ]
    return affirmed + whole


def _figure_source(slide: SlideClaims, sources: Mapping[str, str]) -> str:
    """Where the slide's figures must stand: its cited articles, else its source.

    A slide that cites nothing sums up the others, so any source may hold its figures.
    """
    source = sources.get(slide.source_id)
    if source is None:
        return "\n".join(sources.values())
    articles = _articles(source)
    cited = [
        articles[number]
        for number in _named_articles(slide.citation_label)
        if number in articles
    ]
    return "\n".join(cited) or source


def claim_findings(
    slide: SlideClaims, sources: Mapping[str, str], forbidden: Sequence[str] = ()
) -> list[ClaimFinding]:
    """Every rule the slide breaks, once per rule and words.

    ``sources`` are the stored source texts by id. A cited article must be in the source
    the slide names; one the slide's words mention may be in any stored source.
    """
    source = sources.get(slide.source_id, "")
    figures = _figure_source(slide, sources)
    everything = "\n".join(sources.values())
    found = _wrong_citation(slide.citation_label, source)
    for text in slide.texts:
        plain = " ".join(_TAG.sub("", text).split())
        found.extend(_wording(plain))
        lowered = plain.casefold()
        found.extend(
            ClaimFinding(CLAIM_FORBIDDEN_PHRASE, phrase)
            for phrase in forbidden
            if phrase.casefold() in lowered
        )
        found.extend(
            ClaimFinding(CLAIM_STATISTIC, figure)
            for figure in unsupported_figures(plain, figures)
        )
        found.extend(_unknown_references(plain, everything))
    return list(dict.fromkeys(found))


def cited_articles(label: str, source: str) -> str:
    """The articles of ``source`` that ``label`` names; empty when it names none."""
    articles = _articles(source)
    return "\n".join(
        articles[each] for each in _named_articles(label) if each in articles
    )


def cited_passage(label: str, source: str) -> str:
    """What a prompt shows of a cited source: its articles, or how it starts."""
    cited = cited_articles(label, source)
    return cited[:_PASSAGE_MAX_CHARS] or source[:_SOURCE_START_CHARS]


__all__ = [
    "CLAIM_ARTICLE",
    "CLAIM_FORBIDDEN_PHRASE",
    "CLAIM_LAW_UNSOURCED",
    "CLAIM_STATISTIC",
    "ClaimFinding",
    "SlideClaims",
    "citation_holds",
    "cited_articles",
    "cited_passage",
    "claim_findings",
    "law_without_source",
    "missing_articles",
]
