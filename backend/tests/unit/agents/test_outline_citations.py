"""An outline that leaves a rule without a source is asked for again.

Gherkin: tests/features/educational_mode.feature
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.application.services.carousel import outline_by_mode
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
    ensure_citable_sources,
    generate_outline_for_mode,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_policy_range import (
    expand_policy_for_count,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel.workflow_failure_cause import (
    failure_cause_code,
)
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


def _request(
    known: tuple[str, ...] = ("S1",), checked: tuple[str, ...] = ()
) -> SizedOutlineRequest:
    sizing = SlidePolicyContext(
        policy_version="educational_v1",
        slide_count=8,
        roles=_ROLES,
        known_sources=known,
        checked_sources=checked,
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
    repair = llm.ainvoke.await_args_list[1].args[0][-1].content
    assert "without a usable source: 4." in repair
    assert "one of: S1." in repair
    assert "Return exactly" not in repair
    assert llm.ainvoke.await_count == 2
    assert await agent.generate_outline_for(_request()) == outline
    assert llm.ainvoke.await_count == 2


# Scenario: A rule without a source never reaches the outline approval
async def test_a_gap_that_stays_fails_and_is_not_cached() -> None:
    llm = MagicMock(ainvoke=AsyncMock(return_value=_answer()))
    agent = OutlineAgent(llm)
    with pytest.raises(ValueError, match=r"^outline_citation_missing$"):
        await agent.generate_outline_for(_request())
    llm.ainvoke = AsyncMock(return_value=_answer(_CITATION))
    assert len(await agent.generate_outline_for(_request())) == 8
    llm.ainvoke.assert_awaited_once()


_PARTS = (
    "Lei 15.040/2024\nArt. 113. É livre a indicação.",
    "Lei 15.040/2024\nArt. 86. O prazo é de 30 dias.",
)


# Scenario: A citation of another part of the law
async def test_a_citation_moves_to_the_part_that_holds_the_article() -> None:
    cited = {"source_id": "S1", "label": "Lei 15.040/2024, art. 86"}
    llm = MagicMock(ainvoke=AsyncMock(return_value=_answer(cited)))
    outline = await OutlineAgent(llm).generate_outline_for(
        _request(("S1", "S2"), _PARTS)
    )
    assert outline[3]["citation"] == {**cited, "source_id": "S2"}
    assert outline[2]["citation"] == _CITATION
    llm.ainvoke.assert_awaited_once()


# Scenario: A citation no source holds
@pytest.mark.parametrize(
    "label",
    ["Lei 15.040/2024, art. 900", "Lei 15.040/2024, arts. 86 e 113", "Lei 10.406/2002"],
)
async def test_a_citation_no_source_holds_is_asked_for_again(label: str) -> None:
    wrong = _answer({"source_id": "S1", "label": label})
    llm = MagicMock(ainvoke=AsyncMock(side_effect=[wrong, _answer(_CITATION)]))
    request = _request(("S1", "S2"), _PARTS)
    outline = await OutlineAgent(llm).generate_outline_for(request)
    assert outline[3]["citation"] == _CITATION
    assert llm.ainvoke.await_count == 2
    repair = llm.ainvoke.await_args_list[1].args[0][-1].content
    assert f'Refused: "{label}"' in repair


# Scenario: An outline with missing slides is refused
@pytest.mark.parametrize("count", [1, 4, 7, 9])
async def test_a_wrong_slide_count_is_asked_for_again(count: int) -> None:
    slides = (json.loads(_answer(_CITATION).content) * 2)[:count]
    short = MagicMock(content=json.dumps(slides))
    llm = MagicMock(ainvoke=AsyncMock(side_effect=[short, _answer(_CITATION)]))
    assert len(await OutlineAgent(llm).generate_outline_for(_request())) == 8
    repair = llm.ainvoke.await_args_list[1].args[0][-1].content
    assert f"It has {count} slides. Return exactly 8" in repair

    get_ai_response_cache().clear()
    llm = MagicMock(ainvoke=AsyncMock(return_value=short))
    with pytest.raises(ValueError, match="outline_slide_count_invalid") as caught:
        await OutlineAgent(llm).generate_outline_for(_request())
    assert failure_cause_code(caught.value) == "outline_slide_count_invalid"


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
@pytest.mark.parametrize(
    "sources",
    [
        [],
        [{"content": "  "}],
        [{"content": "\u200b"}],
        [{"content": "https://www.planalto.gov.br/ccivil_03/lei/L15040.htm"}],
        [{"content": "www.susep.gov.br/a https://gov.br/b"}],
        [{"content": "planalto.gov.br/lei.htm"}],
    ],
)
async def test_a_start_without_sources_is_refused(
    monkeypatch: pytest.MonkeyPatch, sources: list[dict[str, str]]
) -> None:
    request = _mode_request(sources)
    load = AsyncMock(return_value=request.brief)
    monkeypatch.setattr(outline_by_mode, "load_content_mode_brief", load)
    with pytest.raises(ValueError, match=r"^outline_sources_required$"):
        await ensure_citable_sources(MagicMock(), "p", request.workflow_input)
    load.return_value = None
    await ensure_citable_sources(MagicMock(), "p", request.workflow_input)


# Scenario: No sources to cite
async def test_an_empty_source_cannot_be_cited() -> None:
    agent = MagicMock(
        generate_outline_for=AsyncMock(return_value=[]),
        radar_hook_candidates=AsyncMock(return_value=[]),
    )
    await generate_outline_for_mode(
        agent,
        _mode_request([
            {"content": "https://gov.br/lei"},
            {"content": "dois https://gov.br/lei"},
        ]),
    )
    sent = agent.generate_outline_for.await_args.args[0]
    assert sent.sizing.known_sources == ("S2",)
    assert sent.sources[1] == "[S2] dois https://gov.br/lei"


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


# Scenario: A citation of another part of the law
@pytest.mark.parametrize(("checks", "sent"), [(True, ("Texto",)), (False, ())])
async def test_only_a_deck_with_claim_rules_checks_the_articles(
    checks: bool, sent: tuple[str, ...]
) -> None:
    agent = MagicMock(
        generate_outline_for=AsyncMock(return_value=[]),
        radar_hook_candidates=AsyncMock(return_value=[]),
    )
    request = replace(_mode_request([{"content": "Texto"}]), checks_claims=checks)
    await generate_outline_for_mode(agent, request)
    sizing = agent.generate_outline_for.await_args.args[0].sizing
    assert sizing.checked_sources == sent
