"""Refuse an outline that a contract with citations could never approve."""

from __future__ import annotations

from collections.abc import Callable

from rag_backend.agents.llm_json_retry import AnswerRefusedError
from rag_backend.agents.pov_outline_mixin import parse_pov_outline
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.citations import (
    CITATION_LABEL_MAX_CHARS,
    ERR_OUTLINE_CITATION_MISSING,
    ERR_OUTLINE_SLIDE_COUNT,
    settle_citations,
    source_ids,
    uncited_positions,
)
from rag_backend.domain.life_insurance_claims import citation_holds
from rag_backend.domain.models.pov_prompts import SlidePolicyContext

_REPAIR_DOMAIN = "carousel_outline_repair"
_REPAIR_NAME = "cited_outline"
_REPAIR_VERSION = "v1"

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
        slides = parse_pov_outline(raw)
        if checked:
            slides = settle_citations(slides, checked, citation_holds)
        missing = uncited_positions(slides, sizing.roles, sizing.known_sources)
        wrong_count = len(slides) != len(sizing.roles)
        if not missing and not wrong_count:
            return slides
        code = ERR_OUTLINE_SLIDE_COUNT if wrong_count else ERR_OUTLINE_CITATION_MISSING
        raise AnswerRefusedError(code, _repair(sizing, len(slides), missing))

    return parse


def _repair(sizing: SlidePolicyContext, got: int, missing: list[int]) -> str:
    text, _model = render_prompt(
        _REPAIR_DOMAIN,
        _REPAIR_NAME,
        {
            "got_slides": got,
            "expected_slides": len(sizing.roles),
            "uncited_slides": missing,
            "known_sources": list(sizing.known_sources),
            "label_max_chars": CITATION_LABEL_MAX_CHARS,
        },
        version=_REPAIR_VERSION,
    )
    return text.strip()


__all__ = ["sized_outline_parser"]
