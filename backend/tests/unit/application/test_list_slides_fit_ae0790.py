"""List slides: a lead-in with a limit, whole points and no leftovers.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

import json
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.written_points import points_request
from rag_backend.application.services.carousel.content_gate_repair import (
    GateRepairCommand,
    run_gate_repair,
)
from rag_backend.application.services.carousel.emphasis_leftovers import (
    drop_leftover_emphasis,
    has_leftover_emphasis,
)
from rag_backend.application.services.carousel.list_body import (
    fresh_draft,
    read_list_body,
)
from rag_backend.application.services.carousel.missing_points import (
    missing_point_requests,
    with_empty_points,
)
from rag_backend.application.services.carousel.owner_autofix_fill import (
    split_key_point,
)
from rag_backend.application.services.carousel.presentation_copy_repair import (
    repair_body_length_and_heading,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_validation import (
    ValidatePayloadCommand,
    validate_slide_payload,
)
from rag_backend.application.services.carousel.presentation_validation_fields import (
    body_budget_for_slide_type,
)
from rag_backend.application.services.carousel.structure_fill import SlideOutline
from rag_backend.application.services.carousel_template.strategies.summary_grid import (
    SummaryGridStrategy,
)
from rag_backend.domain.constants.carousel_presentation import (
    LIST_BODY_MAX_CHARACTERS,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.pov_prompts import (
    PovSlideContext,
    PovThesis,
    SlidePolicyContext,
)
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE, PromptScope
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    FakeRepairer,
    prod_slides,
)

pytestmark = pytest.mark.unit

_LONG = "Uma frase comum sobre a receita do bolo. " * 18
_KEY_POINTS = (
    "Excesso de cenoura aumenta a umidade da massa.",
    "Fermento demais faz o bolo perder sustentação.",
    "Massa fora do ponto compromete o crescimento.",
    "Assar sem atenção ao ponto prejudica o resultado.",
)
_LEAD = "**Ó, gente, massa pesada dá um desaponto. Eu olho primeiro estes pontos.**"
_TITLED_PARAGRAPHS = (
    f"{_LEAD}\n\n"
    "**Cenoura demais na massa**\n\n"
    "Cenoura a mais deixa a massa muito úmida. Aí ela pesa.\n\n"
    "**Fermento sem medida**\n\n"
    "Colocar fermento demais não adianta, não. A massa cresce e cai.\n\n"
    "**Forno sem cuidado**\n\n"
    "Massa fora do ponto também atrapalha. Vou olhando com calma."
)
_TITLED_LINES = (
    "O agente chega ao atendimento\n\n"
    "Conexões na operação\nA novidade está nas conexões do agente.\n\n"
    "Tarefa com contexto\nO agente recebe instruções para uma tarefa.\n\n"
    "Consistência na resposta\nEle busca respostas no formato esperado."
)
_PIPES = (
    "Delegar bem começa pelo processo que você consegue explicar.\n"
    "Escolha uma rotina clara | Selecione uma tarefa específica e repetitiva.\n"
    "Teste sua explicação | Se não consegue explicar, ainda não é hora.\n"
    "Revise para melhorar | Use o tempo liberado para revisar resultados."
)


def _codes(payload: dict[str, object], version: str = POLICY_V4) -> set[str]:
    found = validate_slide_payload(
        ValidatePayloadCommand(
            payload, locale="pt", policy=load_presentation_policy(version)
        )
    )
    return {each.code for each in found if each.field == "body"}


class TestLimit:
    @pytest.mark.parametrize("kind", ["summary", "closing"])
    def test_the_main_text_of_a_list_slide_has_a_limit(self, kind: str) -> None:
        """Scenario: The main text of a list slide has a limit"""
        payload: dict[str, object] = {"slide_type": kind, "heading": "h", "body": _LONG}
        assert "body_too_long" in _codes(payload)
        assert "body_too_long" not in _codes({**payload, "body": "Olhe estes pontos."})

    def test_a_contract_without_points_keeps_its_texts(self) -> None:
        """Scenario: A contract without points keeps its texts"""
        payload: dict[str, object] = {
            "slide_type": "summary",
            "heading": "h",
            "body": _LONG,
        }
        assert "body_too_long" not in _codes(payload, "hero_lower_third_v1")

    def test_a_long_lead_in_is_shortened_like_other_texts(self) -> None:
        policy = load_presentation_policy(POLICY_V4)
        budget = body_budget_for_slide_type("summary", policy)
        assert budget is not None
        assert budget.max_characters == LIST_BODY_MAX_CHARACTERS
        payload = {"slide_type": "summary", "heading": "h", "body": _LONG.strip()}
        found = validate_slide_payload(
            ValidatePayloadCommand(payload, locale="pt", policy=policy)
        )
        body = str(
            repair_body_length_and_heading(payload, tuple(found), policy)["body"]
        )
        assert len(body) <= LIST_BODY_MAX_CHARACTERS
        assert body.endswith(".")


class TestPointsOfTheBody:
    """Scenario: Points written into the main text become the list"""

    def test_paragraphs_under_titles(self) -> None:
        found = read_list_body(_TITLED_PARAGRAPHS)
        assert found is not None
        assert found.lead_in == _LEAD
        assert found.points == (
            ("Cenoura demais na massa", "Cenoura a mais deixa a massa muito úmida."),
            ("Fermento sem medida", "Colocar fermento demais não adianta, não."),
            ("Forno sem cuidado", "Massa fora do ponto também atrapalha."),
        )

    def test_a_title_line_above_its_text(self) -> None:
        found = read_list_body(_TITLED_LINES)
        assert found is not None
        assert found.lead_in == ""
        assert [title for title, _ in found.points] == [
            "Conexões na operação",
            "Tarefa com contexto",
            "Consistência na resposta",
        ]

    def test_title_and_text_on_a_line(self) -> None:
        found = read_list_body(_PIPES)
        assert found is not None
        assert found.lead_in == (
            "Delegar bem começa pelo processo que você consegue explicar."
        )
        assert found.points[1] == (
            "Teste sua explicação",
            "Se não consegue explicar, ainda não é hora.",
        )

    def test_a_marked_list(self) -> None:
        body = "Antes:\n1. Meça: use a xícara.\n2. Prove: sinta o doce.\n3. Asse: olhe."
        found = read_list_body(body)
        assert found is not None
        assert found.lead_in == "Antes:"
        assert found.points[0] == ("Meça", "use a xícara.")

    def test_bold_leads_with_their_text_beside(self) -> None:
        body = "**Meça.** Use a xícara.\n\n**Prove.** Sinta.\n\n**Asse.** Olhe o forno."
        found = read_list_body(body)
        assert found is not None
        assert [title for title, _ in found.points] == ["Meça", "Prove", "Asse"]

    @pytest.mark.parametrize(
        "body",
        [
            "",
            "Uma frase. Outra frase.",
            "Primeiro parágrafo, uma frase.\n\nSegundo parágrafo, outra.\n\nTerceiro.",
            "**Só um**\n\nTexto.\n\n**Dois**\n\nTexto.",
            f"**{'Título longo demais ' * 5}**\n\nTexto.",
        ],
    )
    def test_a_main_text_without_points_stays(self, body: str) -> None:
        """Scenario: A main text without points stays"""
        assert read_list_body(body) is None
        draft: dict[str, object] = {"slide_type": "summary", "draft_text": body}
        assert fresh_draft(dict(draft)) == draft

    def test_the_draft_gets_the_list_of_its_kind(self) -> None:
        draft = fresh_draft({"slide_type": "closing", "draft_text": _PIPES})
        actions = cast(list[dict[str, str]], draft["actions"])
        assert [each["title"] for each in actions] == [
            "Escolha uma rotina clara",
            "Teste sua explicação",
            "Revise para melhorar",
        ]
        assert all(each["icon_name"] for each in actions)
        assert "|" not in str(draft["draft_text"])

    def test_points_the_writer_returned_win(self) -> None:
        own = [{"title": f"T{at}", "body": "Uma frase."} for at in range(3)]
        draft = fresh_draft({
            "slide_type": "summary",
            "draft_text": _TITLED_PARAGRAPHS,
            "summary_points": own,
        })
        assert draft["summary_points"] == own
        assert draft["draft_text"] == _LEAD

    def test_a_slide_of_another_kind_stays(self) -> None:
        draft: dict[str, object] = {"slide_type": "content", "draft_text": _PIPES}
        assert fresh_draft(dict(draft)) == draft


@pytest.mark.parametrize(
    ("role", "name"), [("news", "summary_points"), ("verdict", "actions")]
)
async def test_the_writer_returns_the_points(role: str, name: str) -> None:
    """Scenario: The writer returns the points of a list slide"""
    get_ai_response_cache().clear()
    points = [{"title": f"Passo {at}", "body": "Uma frase."} for at in range(5)]
    answer = {"draft_text": "Olhe estes pontos.", "points": points}
    llm = AsyncMock()
    llm.bind = MagicMock(return_value=llm)
    llm.ainvoke.return_value = MagicMock(content=json.dumps(answer))
    policy = SlidePolicyContext(
        policy_version="hero_lower_third_v5", slide_count=7, role=role
    )
    draft = await ContentDraftAgent(llm).draft_slide(2, "t", ["p"], policy=policy)
    assert draft[name] == points[:4]
    prompt = str(llm.ainvoke.call_args.args[0][0].content)
    asked = points_request(LEGACY_SCOPE, policy)
    assert "Points (required on this slide)" in asked
    assert ("The steps of" in asked) is (role == "verdict")
    assert ("The facts of" in asked) is (role == "news")
    assert prompt.endswith(f"\n\n{asked}")
    assert "This slide shows a list. Its body is a short lead-in" in prompt
    assert f"body: at most {LIST_BODY_MAX_CHARACTERS} characters" in prompt


def test_nothing_is_added_to_the_other_prompts() -> None:
    """Scenario: Only the prompt without a place for points is added to"""
    news, impact = (
        SlidePolicyContext(policy_version="hero_lower_third_v5", slide_count=7, role=r)
        for r in ("news", "impact")
    )
    save = PovSlideContext(pov=PovThesis(thesis="t"), role="save", slide_count=9)
    pov = SlidePolicyContext(policy_version="pov_v1", slide_count=9, pov=save)
    assert points_request(LEGACY_SCOPE, None) == ""
    assert points_request(LEGACY_SCOPE, impact) == ""
    assert points_request(LEGACY_SCOPE, pov) == ""
    assert points_request(PromptScope(pack="business/v4"), news) == ""


class TestKeyPoints:
    @pytest.mark.parametrize("point", _KEY_POINTS)
    def test_a_sentence_is_never_cut(self, point: str) -> None:
        """Scenario: An outline sentence is never cut into a title"""
        assert split_key_point(point, 36) is None

    def test_a_title_of_its_own_is_taken(self) -> None:
        assert split_key_point("Meça o fermento: demais derruba o bolo.", 36) == (
            "Meça o fermento",
            "demais derruba o bolo.",
        )
        assert split_key_point("Meça o fermento. Demais derruba o bolo.", 36) == (
            "Meça o fermento",
            "Demais derruba o bolo.",
        )
        assert split_key_point("Meça o fermento: demais derruba o bolo.", 5) is None

    def test_the_model_is_asked_with_the_planned_points(self) -> None:
        policy = load_presentation_policy(POLICY_V4)
        slides = [_without_points(each) for each in prod_slides()]
        opened = [with_empty_points(each, policy) for each in slides]
        asked = missing_point_requests(opened, policy, _outline())
        assert asked[0].field == "summary_points[0].title"
        assert _KEY_POINTS[1] in asked[0].message

    async def test_without_a_model_each_point_is_whole(self) -> None:
        """Scenario: Without a model the whole sentence is the point"""
        outcome = await run_gate_repair(
            GateRepairCommand(
                slides=[_without_points(each) for each in prod_slides()],
                repairer=FakeRepairer(fail=True),
                policy_version=POLICY_V4,
                outline=_outline(),
            )
        )
        summary = cast(dict[str, object], outcome.slides[1]["presentation_pt"])
        points = cast(list[dict[str, str]], summary["summary_points"])
        assert [(each["title"], each["body"]) for each in points] == [
            ("", point) for point in _KEY_POINTS
        ]

    def test_a_point_without_a_title_is_drawn_without_one(self) -> None:
        page = SummaryGridStrategy().render(
            {
                "number": "2",
                "heading": "h",
                "summary_points": [
                    {"icon_name": "brain", "title": "", "body": _KEY_POINTS[0]}
                ],
            },
            CarouselProject(topic="t", audience="a", niche="n"),
            {},
        )
        assert _KEY_POINTS[0] in page
        assert "summary-title" not in page


def _outline() -> dict[int, SlideOutline]:
    return {2: SlideOutline("Erros", _KEY_POINTS, "summary")}


def _without_points(slide: dict[str, object]) -> dict[str, object]:
    if slide["slide_index"] != 2:
        return slide
    for locale in ("pt", "en"):
        cast(dict[str, object], slide[f"presentation_{locale}"])["summary_points"] = []
    return slide


class TestLeftovers:
    def test_a_repeated_heading_goes_with_its_line(self) -> None:
        """Scenario: A repeated heading goes with its line"""
        heading = "Fermento demais também derruba o bolo"
        payload = {
            "slide_type": "content",
            "heading": heading,
            "body": f"**{heading}, gente**\n\nNa minha cozinha, eu respeito a medida.",
        }
        policy = load_presentation_policy(POLICY_V4)
        found = validate_slide_payload(
            ValidatePayloadCommand(payload, locale="pt", policy=policy)
        )
        repaired = repair_body_length_and_heading(payload, tuple(found), policy)
        assert repaired["body"] == "Na minha cozinha, eu respeito a medida."

    @pytest.mark.parametrize(
        ("text", "kept"),
        [
            ("** , gente** Na minha cozinha.", "Na minha cozinha."),
            ("<strong>, folks</strong> In my kitchen.", "In my kitchen."),
            ("Meça **, ** e asse.", "Meça ,  e asse."),
            ("Meça tudo **, e só depois asse o bolo**.", None),
        ],
    )
    def test_marks_around_leftovers_go(self, text: str, kept: str | None) -> None:
        """Scenario: An emphasis around leftovers never reaches a slide"""
        assert has_leftover_emphasis(text)
        cleaned = drop_leftover_emphasis(text)
        assert not has_leftover_emphasis(cleaned)
        assert "**" not in cleaned
        assert kept is None or cleaned == kept
        payload: dict[str, object] = {
            "slide_type": "content",
            "heading": "h",
            "body": text,
        }
        assert "emphasis_unbalanced" in _codes(payload)

    @pytest.mark.parametrize(
        "text", ["**Meça** a **cenoura**, sempre.", "Sem marcas.", "**...e acabou**"]
    )
    def test_an_emphasis_with_words_stays(self, text: str) -> None:
        assert not has_leftover_emphasis(text)
        assert drop_leftover_emphasis(text) == text
