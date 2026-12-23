"""The quality reviewer of a deck that cites its sources.

Gherkin: tests/features/beta_rehearsal_ae0659.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.application.services.carousel import carousel_rubric_step
from rag_backend.application.services.carousel.carousel_rubric_step import (
    CarouselRubricStep,
    RubricScoreInput,
)

_DRAFTS = [
    {
        "slide_index": 1,
        "title": "Metade cabe ao cônjuge",
        "draft_text": "O resto vai aos herdeiros.",
        "summary_points": [{"title": "Confira o nome", "body": "Na apólice."}],
    },
    {
        "slide_index": 2,
        "title": "Só o título",
        "draft_text": "",
        "summary_points": None,
    },
]


async def _reviewed(
    monkeypatch: pytest.MonkeyPatch, passages: str
) -> tuple[str, float]:
    """What the reviewer reads and how long it may take."""
    limits: list[float] = []

    async def wait_for(answer: Awaitable[object], timeout: float) -> object:
        limits.append(timeout)
        return await answer

    monkeypatch.setattr(asyncio, "wait_for", wait_for)
    monkeypatch.setattr(
        carousel_rubric_step,
        "CarouselRubricAcl",
        MagicMock(return_value=MagicMock(replace_scores=AsyncMock())),
    )
    evaluation = MagicMock(to_state=dict, overall_score=80, passed=True)
    judge = MagicMock(score=AsyncMock(return_value=evaluation))
    await CarouselRubricStep(db=MagicMock(), judge=judge).score(
        RubricScoreInput(
            project_id="p",
            rubric=MagicMock(id="r", version=1),
            slide_drafts=_DRAFTS,
            regenerated=True,
            passages=passages,
        )
    )
    return judge.score.await_args.args[0].content, limits[0]


# Scenario: The reviewer reads the whole slide against its source
async def test_a_sourced_deck_is_read_whole(monkeypatch: pytest.MonkeyPatch) -> None:
    content, limit = await _reviewed(monkeypatch, "[S1] art. 115")
    assert content == (
        "Slide 1: Metade cabe ao cônjuge\nO resto vai aos herdeiros.\n"
        "Confira o nome\nNa apólice.\n\nSlide 2: Só o título"
    )
    assert limit == 240


async def test_a_deck_without_sources_is_read_as_before(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    content, limit = await _reviewed(monkeypatch, "")
    assert (content, limit) == ("Slide 1: O resto vai aos herdeiros.", 90)
