"""A list slide never promises another number of points than it shows.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

import copy

import pytest

from rag_backend.agents.written_points import points_request
from rag_backend.application.services.carousel.content_gate_repair import (
    GateRepairCommand,
    run_gate_repair,
)
from rag_backend.application.services.carousel.list_body import fresh_draft
from rag_backend.application.services.carousel.owner_autofix_plan import (
    AutofixContext,
    plan_autofix,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_validation import (
    ValidatePayloadCommand,
    validate_slide_payload,
)
from rag_backend.application.services.carousel.promised_points import (
    false_promises,
    with_true_counts,
)
from rag_backend.domain.models.pov_prompts import SlidePolicyContext
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE
from rag_backend.domain.promised_count import promised_counts, with_count
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    FakeRepairer,
    prod_slides,
)

pytestmark = pytest.mark.unit

_TITLE = "Antes do próximo pudim, faça estas cinco escolhas"
_POINTS = [
    {"icon_name": "target", "title": f"Escolha {name}", "body": "Mexa com calma."}
    for name in ("de leite", "de fogo", "de forma", "de tempo")
]
_CODE = "points_count_false"


def _payload(heading: str, **more: object) -> dict[str, object]:
    points = copy.deepcopy(_POINTS)
    return {"slide_type": "closing", "heading": heading, "actions": points, **more}


def _held(payload: dict[str, object], version: str = POLICY_V4) -> list[str]:
    found = validate_slide_payload(
        ValidatePayloadCommand(
            payload, locale="pt", policy=load_presentation_policy(version)
        )
    )
    return [f"{each.field}: {each.message}" for each in found if each.code == _CODE]


@pytest.mark.parametrize(
    ("said", "settled"),
    [
        (_TITLE, "Antes do próximo pudim, faça estas quatro escolhas"),
        ("5 cuidados para o pudim", "4 cuidados para o pudim"),
        ("Cinco cuidados para o pudim", "Quatro cuidados para o pudim"),
        ("CINCO ERROS no pudim", "QUATRO ERROS no pudim"),
        ("**Cinco** pequenos hábitos", "**Quatro** pequenos hábitos"),
        ("Três formas de assar melhor", "Quatro formas de assar melhor"),
        ("Leve estas 3 receitas", "Leve estas 4 receitas"),
        ("Make these five choices first", "Make these four choices first"),
        ("Five simple steps before baking", "Four simple steps before baking"),
        ("<strong>5</strong> tips for you", "<strong>4</strong> tips for you"),
        ("Keep these six things", "Keep these four things"),
    ],
)
def test_the_title_counts_the_points(said: str, settled: str) -> None:
    """Scenario: The number in a title is the number of points"""
    draft: dict[str, object] = {
        "slide_type": "closing",
        "title": said,
        "draft_text": "Olhe com calma.",
        "actions": copy.deepcopy(_POINTS),
    }
    written = fresh_draft(draft)
    assert written["title"] == settled
    assert written["actions"] == _POINTS
    assert _held(_payload(said))
    assert not _held(_payload(settled))


@pytest.mark.parametrize(
    "text",
    [
        "Inaugurada em 1750",
        "Pudim pronto em 5 minutos",
        "Nestes 5 anos mudou tudo",
        "Estas 5 semanas mudaram a receita",
        "Mais de 5 erros no pudim",
        "More than five mistakes in one recipe",
        "De 3 a 5 passos por receita",
        "Vinte e cinco erros comuns",
        "Twenty-five mistakes",
        "Os 3 riscos apontados pela OMS",
        "Os 5 passos do Banco Central",
        "Five rules from the FDA",
        "Use 5 ovos na receita",
        "1.5 pontos a mais",
        "R$5 dicas",
        "Um dos 7 sinais",
        "O trajeto foi construído em cinco etapas",
        "Built in five steps",
        "Liberar IA sem 3 checagens?",
        "Olhe com carinho estes dois sinais",
        "Escolha o passo 5",
        "Três bancos mudam juros",
        "Faça estas quatro escolhas",
        "",
    ],
)
def test_a_number_about_the_subject_stays(text: str) -> None:
    """Scenario: A number about the subject stays"""
    payload = _payload(text)
    assert false_promises(payload) == ()
    assert with_true_counts(payload) == payload


def test_a_number_the_points_say_too_is_about_the_subject() -> None:
    """Scenario: A number about the subject stays"""
    payload = _payload("As 3 regras mudaram")
    assert false_promises(payload)
    actions = copy.deepcopy(_POINTS)
    actions[0]["body"] = "As três regras valem desde ontem."
    assert false_promises({**payload, "actions": actions}) == ()


@pytest.mark.parametrize("kind", ["intro", "content", "cta"])
def test_a_cover_may_announce_the_carousel(kind: str) -> None:
    """Scenario: A number about the subject stays"""
    payload = {**_payload("3 sinais de massa pesada"), "slide_type": kind}
    assert false_promises(payload) == ()
    assert not _held(payload)


def test_a_slide_without_points_promises_nothing_yet() -> None:
    assert false_promises({"slide_type": "summary", "heading": "5 dicas"}) == ()


@pytest.mark.parametrize("heading", ["Cinco cuidados", "5 cuidados", "Five steps"])
def test_the_check_names_the_heading(heading: str) -> None:
    """Scenario: A false number holds the slide in each language"""
    (held,) = _held(_payload(heading))
    assert held.startswith("heading: ")
    assert held.endswith("(4, not 5)")


def test_the_main_text_is_checked_and_an_old_contract_is_not() -> None:
    """Scenario: A false number holds the slide in each language"""
    payload = _payload("Antes do pudim", body="Siga estes cinco passos com calma.")
    assert _held(payload)[0].startswith("body: ")
    assert with_true_counts(payload)["body"] == "Siga estes quatro passos com calma."
    assert not _held(payload, "hero_lower_third_v1")


def test_a_text_a_person_added_may_be_counted() -> None:
    added = [{"title": "Extra", "body": "Sirva frio."}]
    assert false_promises(_payload("Cinco cuidados", added=added)) == ()


def test_no_more_than_the_page_shows_is_counted() -> None:
    payload = _payload("Cinco cuidados")
    payload["actions"] = [*_POINTS, _POINTS[0]]
    assert false_promises(payload)[0].shown == 4


def test_two_points_are_left_to_the_model() -> None:
    (found,) = promised_counts("Cinco dicas")
    assert with_count("Cinco dicas", found, 2) == "Cinco dicas"


def _five_of(slides: list[dict[str, object]]) -> dict[str, object]:
    """The closing slide of ``slides``, with a false number in both headings."""
    for slide in slides:
        pt, en = slide["presentation_pt"], slide["presentation_en"]
        assert isinstance(pt, dict)
        assert isinstance(en, dict)
        if pt["slide_type"] == "closing":
            pt.update(heading="Faça estas cinco escolhas", body="")
            en.update(heading="Make these five choices", body="")
            points = [
                {"icon_name": "target", "title": f"Step {at}", "body": "Stir slowly."}
                for at in ("one", "two", "three", "four")
            ]
            pt["actions"], en["actions"] = copy.deepcopy(_POINTS), points
            return slide
    raise AssertionError


def _headings(slide: dict[str, object]) -> list[str]:
    pt, en = slide["presentation_pt"], slide["presentation_en"]
    assert isinstance(pt, dict)
    assert isinstance(en, dict)
    assert len(pt["actions"]) == len(en["actions"]) == 4
    assert [each["title"] for each in pt["actions"]] == [
        each["title"] for each in _POINTS
    ]
    return [str(pt["heading"]), str(en["heading"])]


_SETTLED = ["Faça estas quatro escolhas", "Make these four choices"]


async def test_the_gate_repair_settles_both_languages() -> None:
    """Scenario: The repair writes the true number in both languages"""
    slides = copy.deepcopy(prod_slides())
    index = _five_of(slides)["slide_index"]
    outcome = await run_gate_repair(
        GateRepairCommand(slides, FakeRepairer(), policy_version=POLICY_V4)
    )
    fixed = next(each for each in outcome.slides if each["slide_index"] == index)
    assert _headings(fixed) == _SETTLED
    assert _CODE not in {each.code for each in outcome.report.violations}


def test_the_autofix_settles_both_languages() -> None:
    """Scenario: The repair writes the true number in both languages"""
    slide = _five_of(copy.deepcopy(prod_slides()))
    context = AutofixContext(policy=load_presentation_policy(POLICY_V4))
    plan = plan_autofix([slide], context)
    assert plan.changed
    assert _headings(plan.records[0]) == _SETTLED


@pytest.mark.parametrize("role", ["news", "verdict"])
def test_facts_are_joined_and_not_left_out(role: str) -> None:
    """Scenario: No fact is left out for lack of room"""
    policy = SlidePolicyContext(
        policy_version="hero_lower_third_v5", slide_count=7, role=role
    )
    asked = points_request(LEGACY_SCOPE, policy)
    assert "room for 4 points and no more" in asked
    assert "join the two that belong together" in asked
    assert "Never write in draft_text how many" in asked
