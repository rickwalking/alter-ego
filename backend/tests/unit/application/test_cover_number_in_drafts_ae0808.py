"""The fresh drafts of a carousel leave the writer with a true number on the cover.

Gherkin: tests/features/cover_number_ae0808.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    SlideDraftGenerationParams,
    generate_slide_drafts,
)

pytestmark = pytest.mark.unit

_COVER = "Seis ajustes para a bateria"
_TYPES = ("intro", "summary", "content", "content", "content", "closing", "cta")
_BODIES = (
    "Leia antes de sair de casa.",
    "Cada um cabe na rotina.",
    "A tela gasta mais no sol.",
    "Avisos acordam o aparelho.",
    "Mapas pedem sinal o tempo todo.",
    "Teste um por semana.",
    "Guarde os seis ajustes e revise amanhã.",
)


class _Writer:
    """Writes four points for the summary and three for the closing slide."""

    def __init__(self) -> None:
        self.asked: list[int] = []

    async def draft_slide(self, **given: object) -> dict[str, object]:
        number = cast(int, given["slide_index"])
        self.asked.append(number)
        draft: dict[str, object] = {"draft_text": _BODIES[number - 1]}
        lists = {2: ("summary_points", 4), 6: ("actions", 3)}
        if number in lists:
            name, count = lists[number]
            draft[name] = [
                {"icon_name": "target", "title": f"Ponto {at}", "body": "Faça hoje."}
                for at in "abcd"[:count]
            ]
        return draft


async def _drafts(only: frozenset[int] | None = None) -> list[dict[str, object]]:
    outline: list[dict[str, object]] = [
        {
            "slide_index": number,
            "slide_type": kind,
            "title": _COVER if number == 1 else f"Slide {kind}",
            "key_points": [],
        }
        for number, kind in enumerate(_TYPES, 1)
    ]
    return await generate_slide_drafts(
        cast(ContentDraftAgent, _Writer()),
        SlideDraftGenerationParams(outline, only_slides=only),
    )


async def test_the_cover_is_true_before_the_translation() -> None:
    """Scenario: The items are one list"""
    drafts = await _drafts()
    assert drafts[0]["title"] == "Quatro ajustes para a bateria"
    assert drafts[-1]["draft_text"] == "Guarde os quatro ajustes e revise amanhã."


async def test_a_revision_of_some_slides_is_not_judged() -> None:
    """Scenario: One slide alone is not judged"""
    drafts = await _drafts(frozenset({1, 3, 6}))
    assert drafts[0]["title"] == _COVER
