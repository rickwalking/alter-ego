"""Whole checklist items and specific POV headings.

Gherkin: tests/features/carousel_checklist_items_and_pov_headings_ae0644.feature
"""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.application.services.carousel.checklist_leads import (
    bold_lead_pairs,
)
from rag_backend.application.services.carousel.copy_hygiene_text import (
    ends_on_connector,
    item_split_detail,
)
from rag_backend.application.services.carousel.owner_autofix_fill import (
    SUMMARY_BUDGET,
    ItemBudget,
    split_key_point,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    TextBudget,
)
from rag_backend.application.services.carousel.structure_fill import (
    SlideOutline,
    SlideRef,
    StructureFillContext,
    fill_missing_items,
    summary_budget_of,
)
from rag_backend.domain.constants.carousel import SLIDE_TYPE_SUMMARY
from rag_backend.domain.constants.pov_prompts import (
    POV_NEWS_PROMPT_DOMAIN,
    POV_PROMPT_CONTENT,
    POV_PROMPT_CONTENT_VERSION,
    POV_PROMPT_DOMAIN,
    POV_PROMPT_OUTLINE,
    POV_PROMPT_OUTLINE_VERSION,
)

_POLICY = "pov_hook_v1"
_SAVE_INDEX = 8
_ICONS = ("chart-column", "book-open", "newspaper")
_PROMPTS = Path(__file__).parents[3] / "src" / "rag_backend" / "agents" / "prompts"
_BANNED_HEADINGS = ("Por que eu digo isso", "Minha leitura", "O fato em uma frase")

_LEAD_BODY = (
    "**Mapeie objetivo e sinal de desvio.**\n"
    "Não é sobre confiar no agente, é sobre saber quando ele sai do trilho. "
    "Eu escrevo o alvo em uma linha.\n\n"
    "**Plante tarefas concorrentes de baixo custo.**\n"
    "Gaste o impulso do agente com isca barata. Um exemplo: um diff curto.\n\n"
    "**Trate tempo fora do plano como alerta.**\n"
    "Tempo inesperado não é ruído, é sinal. Eu aciono revisão humana."
)
_PROD_KEY_POINTS = (
    "Mapeie objetivos do agente e sinais de desvio",
    "Plante tarefas concorrentes de baixo custo no caminho",
    "Registre tempo gasto em atividade inesperada como alerta",
    "Use a lentidão para acionar resposta humana",
)
_COLON_KEY_POINTS = (
    "Registre o tempo fora do plano: tempo inesperado é sinal de desvio",
    "Plante tarefas concorrentes baratas: elas expõem o desvio cedo",
    "Defina o alvo em uma linha: o desvio fica observável",
)


def _context(key_points: tuple[str, ...]) -> StructureFillContext:
    policy = load_presentation_policy(_POLICY)
    return StructureFillContext(
        icons=_ICONS,
        outline={
            _SAVE_INDEX: SlideOutline(
                title="Checklist",
                key_points=key_points,
                slide_type=SLIDE_TYPE_SUMMARY,
            )
        },
        summary_budget=summary_budget_of(policy.copy_budgets),
    )


def _fill(body: str, key_points: tuple[str, ...]) -> list[dict[str, object]]:
    payload: dict[str, object] = {"body": body}
    fill_missing_items(
        payload,
        SlideRef(index=_SAVE_INDEX, slide_type=SLIDE_TYPE_SUMMARY),
        _context(key_points),
    )
    points = payload["summary_points"]
    assert isinstance(points, list)
    return points


@pytest.mark.unit
class TestBoldLeadChecklist:
    """Scenario: Bold-lead body paragraphs become the checklist items."""

    def test_the_prod_slide_gets_whole_items_from_its_body(self) -> None:
        points = _fill(_LEAD_BODY, _PROD_KEY_POINTS)

        assert [point["title"] for point in points] == [
            "Mapeie objetivo e sinal de desvio",
            "Plante tarefas concorrentes de baixo custo",
            "Trate tempo fora do plano como alerta",
        ]
        assert [point["body"] for point in points] == [
            "Não é sobre confiar no agente, é sobre saber quando ele sai do trilho.",
            "Gaste o impulso do agente com isca barata.",
            "Tempo inesperado não é ruído, é sinal.",
        ]
        assert [point["icon_name"] for point in points] == list(_ICONS)

    def test_html_strong_leads_are_read_too(self) -> None:
        body = (
            "<strong>Map the goal.</strong> Know when it drifts. More.\n"
            "<strong>Plant cheap tasks.</strong> They expose drift.\n"
            "<strong>Treat idle time as an alert.</strong> It is a signal."
        )

        assert bold_lead_pairs(body, SUMMARY_BUDGET.title) == (
            ("Map the goal", "Know when it drifts."),
            ("Plant cheap tasks", "They expose drift."),
            ("Treat idle time as an alert", "It is a signal."),
        )


@pytest.mark.unit
class TestSummaryBudget:
    """Scenario: The fill uses the contract's summary budgets."""

    def test_pov_contract_allows_sixty_and_ninety(self) -> None:
        policy = load_presentation_policy(_POLICY)

        assert summary_budget_of(policy.copy_budgets) == ItemBudget(title=60, body=90)

    def test_a_contract_without_summary_budgets_keeps_the_default(self) -> None:
        assert summary_budget_of({}) == SUMMARY_BUDGET

    def test_each_budget_is_read_on_its_own(self) -> None:
        budgets = {"summary_point_body": TextBudget(max_characters=70)}

        assert summary_budget_of(budgets) == ItemBudget(
            title=SUMMARY_BUDGET.title, body=70
        )


@pytest.mark.unit
class TestFallbackToKeyPoints:
    """Scenario: A body with fewer than three bold leads falls back to the key points."""

    def test_two_leads_are_not_enough(self) -> None:
        body = "**Mapeie o alvo.**\nSaiba o desvio.\n\n**Plante iscas.**\nBaratas."

        points = _fill(body, _COLON_KEY_POINTS)

        assert [point["title"] for point in points] == [
            "Registre o tempo fora do plano",
            "Plante tarefas concorrentes baratas",
            "Defina o alvo em uma linha",
        ]
        assert points[0]["body"] == "Tempo inesperado é sinal de desvio"

    def test_no_body_uses_the_key_points(self) -> None:
        points = _fill("", _COLON_KEY_POINTS)

        assert len(points) == len(_COLON_KEY_POINTS)


@pytest.mark.unit
class TestLeadEdges:
    """Bold-lead parsing edges."""

    def test_a_lead_over_the_title_budget_is_skipped(self) -> None:
        """Scenario: A bold lead longer than the title budget is skipped, never cut"""
        long_lead = "Registre " + "muito " * 10 + "tempo."
        body = f"**{long_lead}**\nPorque sim."

        assert len(long_lead) > SUMMARY_BUDGET.title
        assert bold_lead_pairs(body, SUMMARY_BUDGET.title) == ()

    def test_a_lead_without_a_following_sentence_is_skipped(self) -> None:
        """Scenario: A paragraph with a bold lead but nothing after it yields no item"""
        assert bold_lead_pairs("**Só o título.**", SUMMARY_BUDGET.title) == ()

    def test_a_paragraph_without_a_lead_is_skipped(self) -> None:
        assert bold_lead_pairs("Texto comum. Sem destaque.", 60) == ()

    def test_an_empty_body_has_no_pairs(self) -> None:
        assert bold_lead_pairs("", 60) == ()


@pytest.mark.unit
class TestWordSplitTitles:
    """Scenario: A word-split title never ends on a preposition or article."""

    def test_the_prod_key_point_title_drops_the_dangling_em(self) -> None:
        pair = split_key_point(_PROD_KEY_POINTS[2], SUMMARY_BUDGET.title)

        assert pair is not None
        title, body = pair
        assert title == "Registre tempo gasto"
        assert body == "em atividade inesperada como alerta"
        assert not ends_on_connector(title)


@pytest.mark.unit
class TestItemSplitDetail:
    """The title-split detector."""

    @pytest.mark.parametrize(
        ("title", "word"),
        [
            ("Registre tempo gasto em", "em"),
            ("Log time spent on", "on"),
            ("Use a lentidão para", "para"),
            ("Comece com dois ou", "ou"),
        ],
    )
    def test_a_connector_ending_is_reported(self, title: str, word: str) -> None:
        """Scenario: A title cut on a connector is reported as a split"""
        assert item_split_detail(title) == f'title ends on "{word}"'

    @pytest.mark.parametrize(
        "title", ["Plano A", "Mapeie objetivos do agente", "**Use a lentidão**", ""]
    )
    def test_whole_titles_are_not_reported(self, title: str) -> None:
        """Scenario: A capital single letter is a label, not a cut"""
        assert item_split_detail(title) == ""


def _content_prompt(domain: str, role: str) -> str:
    """The rendered content prompt, whitespace-normalized (YAML wraps lines)."""
    prompt, _ = render_prompt(
        domain,
        POV_PROMPT_CONTENT,
        variables={
            "role": role,
            "slide_number": 3,
            "slide_count": 9,
            "title": "t",
            "key_points": "k",
            "locale": "pt",
            "phase": "content",
            "thesis": "tese",
            "personal_proof": "",
            "hook_text": "h",
            "cta_copy": "c",
            "presentation_policy_context": "",
            "quality_rubric": "",
            "persona_context": "",
            "slide_limits": "L",
            "quotes": [],
        },
        version=POV_PROMPT_CONTENT_VERSION,
    )
    return " ".join(prompt.split())


def _outline_prompt(domain: str) -> str:
    """The rendered outline prompt, whitespace-normalized."""
    prompt, _ = render_prompt(
        domain,
        POV_PROMPT_OUTLINE,
        variables={
            "slide_count": 9,
            "thesis": "tese",
            "personal_proof": "",
            "topic": "x",
            "audience": "devs",
            "brief": "b",
            "sources": "s",
            "pov_format": "tese",
            "roles": ["hook", "pov", "save"],
            "presentation_policy_context": "",
            "persona_context": "",
            "revision_notes": "",
            "quotes": [],
        },
        version=POV_PROMPT_OUTLINE_VERSION,
    )
    return " ".join(prompt.split())


@pytest.mark.unit
class TestPovPrompts:
    """Scenario: POV prompts forbid canned label headings."""

    @pytest.mark.parametrize("domain", [POV_PROMPT_DOMAIN, POV_NEWS_PROMPT_DOMAIN])
    def test_new_versions_are_the_defaults_and_old_ones_stay(self, domain: str) -> None:
        assert POV_PROMPT_CONTENT_VERSION == "v5"
        assert POV_PROMPT_OUTLINE_VERSION == "v2"
        assert (_PROMPTS / domain / "v4" / "content.yaml").is_file()
        assert (_PROMPTS / domain / "v1" / "outline.yaml").is_file()

    @pytest.mark.parametrize("domain", [POV_PROMPT_DOMAIN, POV_NEWS_PROMPT_DOMAIN])
    def test_content_forbids_label_headings(self, domain: str) -> None:
        prompt = _content_prompt(domain, "pov")

        for heading in _BANNED_HEADINGS:
            assert f'"{heading}"' in prompt.split("Proibidos como heading")[1]
        assert '"Por que eu digo isso": comece' not in prompt
        assert 'deste slide: "Eu leio isso como' not in prompt

    @pytest.mark.parametrize("domain", [POV_PROMPT_DOMAIN, POV_NEWS_PROMPT_DOMAIN])
    def test_save_role_requires_standalone_titles(self, domain: str) -> None:
        prompt = _content_prompt(domain, "save")

        assert "SEMPRE em summary_points" in prompt
        assert "Nunca divida uma frase" in prompt

    @pytest.mark.parametrize("domain", [POV_PROMPT_DOMAIN, POV_NEWS_PROMPT_DOMAIN])
    def test_outline_forbids_label_titles(self, domain: str) -> None:
        prompt = _outline_prompt(domain)
        rules = prompt.split("Proibidos (e variações)")[1]

        for heading in _BANNED_HEADINGS:
            assert f'"{heading}"' in rules
        assert '"Por que eu digo isso": a linha' not in prompt
        assert '"Ação completa que se entende sozinha: por que ou como"' in prompt
