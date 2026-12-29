"""Take out words that only say a source's date or author is unknown. Pure.

"Droga Raia, sem data no material" is "Droga Raia". Only a remark that stands alone
between commas, brackets or dashes goes; a sentence about a missing date is the text's
own subject and stays, and so does a list of what something is without ("sem pauta, sem
data, sem dono"). An address and a JSON text are safe.
"""

from __future__ import annotations

import re

_FACT_PT = r"(?:data|autor(?:ia|a)?|fonte|origem|editora|ve[íi]culo|ano)"
_FACT_EN = r"(?:date|author|year|publisher|source|byline)"
_KIND_PT = r"(?:[ \t]+(?:de|da)[ \t]+(?:publica[çc][ãa]o|pesquisa|mat[ée]ria))?"
_STATED_PT = (
    r"(?:informad|identificad|divulgad|especificad|fornecid|indicad|definid|conhecid)"
    r"[oa]s?|dispon[íi]ve(?:l|is)"
)
_STATED_EN = (
    r"given|provided|stated|available|listed|known|specified|disclosed|identified"
)
_WHERE = (
    r"(?:[ \t]+(?:n[oa]|in|on)(?:[ \t]+the)?[ \t]+"
    r"(?:material|texto|fonte|conte[úu]do|artigo|p[áa]gina|text|source|article|page))?"
)
_REMARKS = (
    rf"sem[ \t]+{_FACT_PT}{_KIND_PT}(?:[ \t]+(?:{_STATED_PT}))?{_WHERE}",
    rf"(?:com[ \t]+)?{_FACT_PT}{_KIND_PT}[ \t]+(?:n[ãa]o[ \t]+(?:{_STATED_PT})"
    rf"|desconhecid[oa]){_WHERE}",
    r"(?:with[ \t]+)?(?:no|without(?:[ \t]+an?)?)[ \t]+"
    rf"(?:publication[ \t]+)?{_FACT_EN}(?:[ \t]+(?:{_STATED_EN}))?{_WHERE}",
    rf"(?:publication[ \t]+)?{_FACT_EN}[ \t]+(?:not[ \t]+(?:{_STATED_EN})"
    rf"|unknown|unavailable|unidentified){_WHERE}",
    rf"unknown[ \t]+{_FACT_EN}",
    r"undated",
    r"s\.[ \t]?d\.?|s/d|n\.[ \t]?d\.?|s\.[ \t]?a\.",
)
_ONE = rf"(?:{'|'.join(_REMARKS)})"
_REMARK = rf"{_ONE}(?:[ \t]*(?:[,;/]|\b(?:e|nem|and|or)\b)[ \t]*{_ONE})*"
_SOURCE_LINE = re.compile(
    r"^[ \t]*[*_]*(?:Fontes?|Sources?)[*_]*:[*_]*[ \t]*"
    rf"(?:{_REMARK}|(?:n[ãa]o|not)[ \t]+(?:{_STATED_PT}|{_STATED_EN})"
    r"|desconhecida|unknown)[.*_ \t]*(?:\n|$)",
    re.IGNORECASE | re.MULTILINE,
)
_BRACKETED = re.compile(rf"[ \t]*[(\[][ \t]*{_REMARK}[ \t]*[)\]]", re.IGNORECASE)
_BETWEEN = re.compile(
    rf"[ \t]*(?P<mark>[,;]|[ \t][-\u2013\u2014])[ \t]*(?P<remark>{_REMARK})"
    r"(?P<after>[ \t]*[,;][ \t]*(?=\S)|(?=[ \t]*(?:[.!?)\]\n\r\"\\<*;]|$)))",
    re.IGNORECASE,
)
_PIECE = re.compile(r"[,;.!?\n]")
_LACKS = re.compile(r"[ \t,;-]*(sem|no|without)[ \t]", re.IGNORECASE)
_LOWER_WORD = re.compile(r"[a-zà-ÿ]+(?![\w.@/])")


def _lists_what_lacks(match: re.Match[str]) -> bool:
    """Whether the remark is one item of "sem pauta, sem data, sem dono".

    "no" is also Portuguese for "in the", so it counts only where it opens the item.
    """
    lacks = _LACKS.match(match["remark"])
    if lacks is None:
        return False
    word = lacks[1].casefold()
    before = _PIECE.split(match.string[: match.start()])[-1].casefold()
    after = match.string[match.end() :].lstrip(" ,;").casefold()
    if after.startswith(f"{word} "):
        return True
    return before.lstrip().startswith(f"{word} ") or (
        word != "no" and f" {word} " in before
    )


def _joined(match: re.Match[str]) -> str:
    if _lists_what_lacks(match):
        return match[0]
    after = match["after"]
    if not after:
        return ""
    goes_on = _LOWER_WORD.match(match.string, match.end())
    return " " if goes_on and match["mark"] == "," else after.strip() + " "


def without_unknown_facts(text: str) -> str:
    """``text`` without remarks that a date, an author or a source is not known."""
    cleaned = _BRACKETED.sub("", _SOURCE_LINE.sub("", text))
    while (shorter := _BETWEEN.sub(_joined, cleaned)) != cleaned:
        cleaned = shorter
    return cleaned


__all__ = ["without_unknown_facts"]
