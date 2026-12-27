"""The planner changes only what a person asked for.

Gherkin: tests/features/feedback_rounds_ae0745.feature
"""

from __future__ import annotations

import json
from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.agents.outline_revision import parse_revision, revision_prompt
from rag_backend.domain.citations import ERR_OUTLINE_CITATION_MISSING
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.models.outline_revision import OutlineRevisionRequest
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.prompt_scope import PackVoice, PromptScope

pytestmark = pytest.mark.unit

_CITATION = {"source_id": "S1", "label": "Lei, art. 1"}


def _slides(count: int = 3) -> list[dict[str, object]]:
    return [
        {
            "slide_index": number,
            "role": "rule" if number == 2 else "hook",
            "title": f"Slide {number}",
            "key_points": [f"Ponto {number}"],
            "slide_type": "content",
        }
        for number in range(1, count + 1)
    ]


def _request(**changes: object) -> OutlineRevisionRequest:
    base = OutlineRevisionRequest(
        topic="Chatbot no seguro",
        audience="Famílias",
        brief="Dizer quem responde",
        slides=_slides(),
        wish="O slide 2 está errado",
        sources=["[S1] Art. 1 diz a regra"],
    )
    return replace(base, **changes)


def _answer(*changes: dict[str, object], **rest: object) -> str:
    return json.dumps({"changes": list(changes), "said": "", **rest})


def _change(index: int, **fields: object) -> dict[str, object]:
    return {"slide_index": index, "title": "Novo", "key_points": ["Outro"], **fields}


def test_only_the_answered_slide_changes() -> None:
    # Scenario: Only the asked slide of the plan changes
    request = _request()
    revision = parse_revision(
        request, _answer(_change(2), said="Corrigi o slide 2.", refused=False)
    )
    assert revision.changed == (2,)
    assert revision.slides[1]["title"] == "Novo"
    assert revision.slides[1]["key_points"] == ["Outro"]
    assert revision.slides[1]["role"] == "rule"
    assert [revision.slides[0], revision.slides[2]] == [
        request.slides[0],
        request.slides[2],
    ]
    assert revision.said == "Corrigi o slide 2."
    assert revision.refused is False


@pytest.mark.parametrize(
    "change",
    [
        {"slide_index": 9, "title": "Fora"},
        {"slide_index": 0, "title": "Fora"},
        {"slide_index": "2", "title": "Texto"},
        {"slide_index": 2, "title": "  ", "key_points": [" ", 3]},
        {"slide_index": 2, "title": "Slide 2", "key_points": ["Ponto 2"]},
        "slide 2",
    ],
)
def test_an_answer_that_says_nothing_new_changes_nothing(change: object) -> None:
    request = _request()
    raw = json.dumps({"changes": [change], "said": None, "refused": True})
    revision = parse_revision(request, raw)
    assert revision.slides == request.slides
    assert (revision.changed, revision.said, revision.refused) == ((), "", True)


@pytest.mark.parametrize("raw", ["não é json", "[]", '{"changes": "2"}'])
def test_a_broken_answer_is_refused(raw: str) -> None:
    with pytest.raises((ValueError, TypeError), match=ERR_INVALID_JSON):
        parse_revision(_request(), raw)


def test_the_whole_situation_is_in_the_prompt() -> None:
    # Scenario: Wishes of earlier rounds stay in force
    persona = MagicMock(spec=PersonaProfile)
    persona.name = "Autora"
    persona.preferred_phrases = persona.forbidden_phrases = []
    for field in (
        "description",
        "opinion_expression",
        "sentence_structure_preferences",
        "paragraph_style",
    ):
        setattr(persona, field, "simples")
    prompt = revision_prompt(
        _request(
            earlier=("Cite o chatbot",),
            thesis="A IA não responde sozinha",
            goal="Siga a página",
            roles=("hook", "rule", "cta"),
            known_sources=("S1",),
            persona=persona,
            prompts=PromptScope(
                voice=PackVoice(profile_name="Casa", forbidden_phrases=("garantido",)),
                draws_objects=True,
            ),
        )
    )
    for text in (
        "<pedido>\nO slide 2 está errado\n</pedido>",
        "- Cite o chatbot",
        '"title": "Slide 3"',
        "A IA não responde sozinha",
        "Siga a página",
        "2. rule",
        "sempre 3 slides",
        "Art. 1 diz a regra",
        "Autora",
        "garantido",
        '"visual"',
    ):
        assert text in prompt
    assert "slide_type" not in prompt


def test_a_plain_deck_has_no_extra_blocks() -> None:
    prompt = revision_prompt(_request(sources=[]))
    for absent in ("<pedidos_anteriores>", "<tese>", "citation", "<proibidas>"):
        assert absent not in prompt
    assert "<fontes>\n-\n</fontes>" in prompt


async def test_a_rule_without_its_source_goes_back_to_the_planner() -> None:
    # Scenario: A changed rule needs a source that holds it
    llm = AsyncMock()
    wrong = _answer(_change(2, citation={"source_id": "S7", "label": "Lei"}))
    right = _answer(_change(2, citation=_CITATION))
    llm.ainvoke.side_effect = [MagicMock(content=wrong), MagicMock(content=right)]
    request = _request(roles=("hook", "rule", "hook"), known_sources=("S1",))

    revision = await OutlineAgent(llm=llm).revise_outline(request)

    assert revision.slides[1]["citation"] == _CITATION
    asked_again = llm.ainvoke.call_args_list[1].args[0][-1].content
    assert "sem uma fonte que a sustente: 2" in asked_again


def test_an_old_rule_without_a_source_does_not_hold_the_round() -> None:
    request = _request(roles=("hook", "rule", "rule"), known_sources=("S1",))
    revision = parse_revision(request, _answer(_change(3, citation=_CITATION)))
    assert revision.changed == (3,)


def test_a_cited_article_has_to_be_in_the_source() -> None:
    request = _request(
        roles=("hook", "rule", "hook"),
        known_sources=("S1",),
        checked_sources=("Lei nº 1. Art. 1. Regra.",),
    )
    wrong = {"source_id": "S1", "label": "Lei nº 1, art. 99"}
    with pytest.raises(ValueError, match=ERR_OUTLINE_CITATION_MISSING):
        parse_revision(request, _answer(_change(2, citation=wrong)))
