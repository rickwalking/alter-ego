"""Refuse an outline that a contract with citations could never approve."""

from __future__ import annotations

from collections.abc import Callable

from rag_backend.agents.llm_json_retry import AnswerRefusedError
from rag_backend.agents.pov_outline_mixin import parse_pov_outline
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL,
    CITATION_LABEL_MAX_CHARS,
    ERR_OUTLINE_CITATION_MISSING,
    ERR_OUTLINE_SLIDE_COUNT,
    clean_citation,
    settle_citations,
    source_ids,
    uncited_positions,
)
from rag_backend.domain.constants.presentation_roles import CITED_ROLES, ROLE_NEWS
from rag_backend.domain.life_insurance_claims import citation_holds
from rag_backend.domain.models.pov_prompts import SlidePolicyContext

_REPAIR_DOMAIN = "carousel_outline_repair"
_REPAIR_NAME = "cited_outline"
_REPAIR_VERSION = "v1"
_REPAIR_VERSION_CHECKED = "v2"
_NEWS_DOMAIN, _NEWS_NAME, _NEWS_VERSION = "carousel_news_sources", "cite", "v1"

OutlineParser = Callable[[str], list[dict[str, object]]]


def sized_outline_parser(sizing: SlidePolicyContext) -> OutlineParser:
    """The parser of a role outline.

    When the contract asks for citations, an outline with a missing slide or a rule
    without a known source is refused: the model is told what to change and the
    answer is not cached, so the gap never reaches the outline approval. With
    ``checked_sources``, an article no source holds is a gap too.
    """
    if not sizing.known_sources:
        return parse_pov_outline

    texts = sizing.checked_sources
    checked = dict(zip(source_ids(len(texts)), texts, strict=True))

    def parse(raw: str) -> list[dict[str, object]]:
        given = parse_pov_outline(raw)
        slides = settle_citations(given, checked, citation_holds) if checked else given
        missing = uncited_positions(slides, sizing.roles, sizing.known_sources)
        wrong_count = len(slides) != len(sizing.roles)
        if not missing and not wrong_count:
            return slides
        code = ERR_OUTLINE_SLIDE_COUNT if wrong_count else ERR_OUTLINE_CITATION_MISSING
        raise AnswerRefusedError(code, _repair(sizing, given, missing))

    return parse


def _refused(slides: list[dict[str, object]], missing: list[int]) -> list[str]:
    """The labels of the citations that were not accepted."""
    cited = [
        clean_citation(slides[position - 1].get(CITATION_KEY)) for position in missing
    ]
    return [each[CITATION_LABEL] for each in cited if each is not None]


def _repair(
    sizing: SlidePolicyContext, slides: list[dict[str, object]], missing: list[int]
) -> str:
    checked = bool(sizing.checked_sources)
    refused = {"refused_citations": _refused(slides, missing)} if checked else {}
    text, _model = render_prompt(
        _REPAIR_DOMAIN,
        _REPAIR_NAME,
        {
            "got_slides": len(slides),
            "expected_slides": len(sizing.roles),
            "uncited_slides": missing,
            "known_sources": list(sizing.known_sources),
            "label_max_chars": CITATION_LABEL_MAX_CHARS,
            **refused,
        },
        version=_REPAIR_VERSION_CHECKED if checked else _REPAIR_VERSION,
    )
    return text.strip()


def news_sources_prompt(sizing: SlidePolicyContext) -> str:
    """What a news outline is asked besides, where its slides show their sources."""
    if ROLE_NEWS not in sizing.roles or not sizing.known_sources:
        return ""
    roles = [each for each in dict.fromkeys(sizing.roles) if each in CITED_ROLES]
    text, _model = render_prompt(
        _NEWS_DOMAIN,
        _NEWS_NAME,
        {
            "cited_roles": roles,
            "known_sources": list(sizing.known_sources),
            "label_max_chars": CITATION_LABEL_MAX_CHARS,
        },
        version=_NEWS_VERSION,
    )
    return text.strip()


__all__ = ["news_sources_prompt", "sized_outline_parser"]
