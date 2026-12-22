"""An outline that leaves a rule without a source is asked for again.

Gherkin: tests/features/educational_mode.feature
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.editorial_distribution_persist import (
    _merged_extras,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
    generate_outline_for_mode,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_policy_range import (
    expand_policy_for_count,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.domain.models.pov_prompts import (
    SizedOutlineRequest,
    SlidePolicyContext,
)
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache

_ROLES = ("hook", "overview", "rule", "rule", "rule", "twist", "save", "cta")
_CITATION = {"source_id": "S1", "label": "Lei 15.040/2024"}


@pytest.fixture(autouse=True)
def _empty_cache() -> Iterator[None]:
    get_ai_response_cache().clear()
    yield
    get_ai_response_cache().clear()


def _answer(fourth: dict[str, str] | None = None) -> MagicMock:
    """A model answer whose fourth slide, a rule, carries ``fourth``."""
    slides: list[dict[str, object]] = [
        {"title": f"T{n}", "key_points": ["p"], "citation": _CITATION}
        for n in range(1, 9)
    ]
    slides[3]["citation"] = fourth
    return MagicMock(content=json.dumps(slides))


def _request(known: tuple[str, ...] = ("S1",)) -> SizedOutlineRequest:
    sizing = SlidePolicyContext(
        policy_version="educational_v1",
        slide_count=8,
        roles=_ROLES,
        known_sources=known,
    )
    return SizedOutlineRequest(topic="t", audience="a", brief="b", sizing=sizing)


# Scenario: A rule without a source never reaches the outline approval
@pytest.mark.parametrize(
    "bad",
    [
        None,
        {"source_id": "S9", "label": "Lei"},
        {"source_id": "S1", "label": "x" * 61},
    ],
)
async def test_a_gap_is_asked_for_again(bad: dict[str, str] | None) -> None:
    llm = MagicMock(ainvoke=AsyncMock(side_effect=[_answer(bad), _answer(_CITATION)]))
    agent = OutlineAgent(llm)
    outline = await agent.generate_outline_for(_request())
    assert outline[3]["citation"] == _CITATION
    assert llm.ainvoke.await_count == 2
    assert await agent.generate_outline_for(_request()) == outline
    assert llm.ainvoke.await_count == 2


# Scenario: A rule without a source never reaches the outline approval
async def test_a_gap_that_stays_fails_and_is_not_cached() -> None:
    llm = MagicMock(ainvoke=AsyncMock(return_value=_answer()))
    agent = OutlineAgent(llm)
    with pytest.raises(ValueError, match=r"citation_missing: slides \[4\]"):
        await agent.generate_outline_for(_request())
    llm.ainvoke = AsyncMock(return_value=_answer(_CITATION))
    assert len(await agent.generate_outline_for(_request())) == 8
    llm.ainvoke.assert_awaited_once()


# Scenario: Other decks do not need citations
async def test_a_contract_without_citations_takes_the_first_answer() -> None:
    llm = MagicMock(ainvoke=AsyncMock(return_value=_answer()))
    assert len(await OutlineAgent(llm).generate_outline_for(_request(()))) == 8
    llm.ainvoke.assert_awaited_once()


def _mode_request(sources: list[dict[str, str]]) -> ModeOutlineRequest:
    policy = expand_policy_for_count(load_presentation_policy("educational_v1"), 8)
    return ModeOutlineRequest(
        workflow_input=EditorialWorkflowStartInput(
            topic="t", audience="a", brief="b", sources=sources
        ),
        brief=ContentModeBrief(content_mode="educational", policy=policy),
    )


# Scenario: No sources to cite
async def test_an_outline_without_sources_calls_no_model() -> None:
    agent = MagicMock(generate_outline_for=AsyncMock())
    with pytest.raises(ValueError, match="outline_sources_required"):
        await generate_outline_for_mode(agent, _mode_request([]))
    agent.generate_outline_for.assert_not_awaited()


# Scenario: A rule without a source never reaches the outline approval
async def test_the_agent_is_told_which_sources_exist() -> None:
    agent = MagicMock(
        generate_outline_for=AsyncMock(return_value=[]),
        radar_hook_candidates=AsyncMock(return_value=[]),
    )
    await generate_outline_for_mode(
        agent, _mode_request([{"content": "um"}, {"content": "dois"}])
    )
    sent = agent.generate_outline_for.await_args.args[0]
    assert sent.sizing.known_sources == ("S1", "S2")


def _copy(citation: dict[str, str] | None) -> SlideData:
    return SlideData(
        slide_number=3,
        slide_type="content",
        heading="h",
        body="b",
        citation=citation,
    )


# Scenario: A stored slide gains its citation
def test_new_copy_adds_a_citation_and_never_removes_one() -> None:
    stored = _merged_extras(None, _copy(_CITATION))
    assert stored is not None
    assert stored["citation"] == _CITATION
    kept = _merged_extras(stored, _copy(None))
    assert kept is not None
    assert kept["citation"] == _CITATION
