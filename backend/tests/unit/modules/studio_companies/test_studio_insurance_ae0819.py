"""The rules an insurance studio gets, and when the question is asked again.

Gherkin: tests/features/insurance_publishing_ae0819.feature
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from langgraph.checkpoint.memory import MemorySaver
from pydantic import ValidationError

from rag_backend.application.services.carousel.claims_gate import (
    refused_words,
    slide_violations,
)
from rag_backend.application.services.carousel.claims_policy import claim_rules_of
from rag_backend.bootstrap.company_channels import read_workflow_states
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_CLAIM_RULES,
)
from rag_backend.domain.models.slide_look import hand_texts
from rag_backend.modules.business_profile import (
    BusinessProfile,
    InsuranceAnswer,
    insurance_rules,
    is_named_for_insurance,
    new_studio_key,
    speaks_of_insurance,
)
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.errors import InsuranceAskAgainError
from rag_backend.modules.studio_companies.domain.profile import (
    ensure_answer_fits,
    studio_profile,
)
from tests.support.insured_studio import FACTS
from tests.support.studio_company import ANSWERS


def _answers(**changed: object) -> StudioAnswers:
    return StudioAnswers.model_validate({**ANSWERS, **changed})


def _profile(insurance: object) -> BusinessProfile:
    return studio_profile(new_studio_key(), _answers(insurance=insurance))


# Scenario: The studio asks about insurance
def test_an_insurance_studio_gets_the_rules() -> None:
    rules, profile = insurance_rules(), _profile(FACTS)
    assert profile.gates.compliance == "life_insurance/v1"
    assert profile.gates.footer_disclaimer == rules.gates.footer_disclaimer
    assert profile.sources == rules.sources
    assert "susep.gov.br" in profile.sources.allowed_domains
    assert profile.persona is not None
    banned = profile.persona.forbidden_phrases
    assert {"cobertura total", "você sabia que"} <= set(banned)
    assert profile.identity.broker_registration == FACTS["registration"]
    assert profile.gates.approver is not None
    assert profile.gates.approver.name == FACTS["approver_name"]
    assert profile.identity.creator_name == ANSWERS["name"]
    assert "segurosdevida.demo" not in profile.model_dump_json()


# Scenario: The studio asks about insurance
@pytest.mark.parametrize(
    ("said", "kept"),
    [
        (None, InsuranceAnswer.UNANSWERED),
        ({"sells": False}, InsuranceAnswer.NO),
        ({"sells": False, "asked_again": True}, InsuranceAnswer.NO_AGAIN),
    ],
)
def test_another_studio_keeps_its_answer(said: object, kept: InsuranceAnswer) -> None:
    gates = _profile(said).gates
    assert (gates.compliance, gates.insurance, gates.approver) == ("none", kept, None)


# Scenario: Facts of the company are missing
@pytest.mark.parametrize(
    "wrong", [{"registration": "SUSEP"}, {"insurer": "x"}, {"approver_name": " "}]
)
def test_a_fact_that_says_nothing(wrong: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        _answers(insurance={**FACTS, **wrong})


# Scenario: A no that does not fit
@pytest.mark.parametrize(
    "text",
    [
        "Corretora de seguros",
        "Como contratar um seguro de vida",
        "O que a apólice cobre",
        "Cotação de seguros para empresas",
        "Vendemos seguro auto",
        "Life insurance for families",
        "Seguros  para   carros",
    ],
)
def test_speaks_of_insurance(text: str) -> None:
    assert speaks_of_insurance((text,))


# Scenario: A no that does not fit
@pytest.mark.parametrize(
    "text",
    [
        "Receitas de pão seguro para celíacos",
        "Um jeito seguro de investir",
        "Segurança no trabalho",
        "Como ficar seguro na praia",
        "",
    ],
)
def test_speaks_of_something_else(text: str) -> None:
    assert not speaks_of_insurance((text,))


# Scenario: A no that does not fit
def test_the_name_of_the_company_counts() -> None:
    assert is_named_for_insurance("Silva Seguros")
    assert not is_named_for_insurance("Porto Seguro Pousada")
    with pytest.raises(InsuranceAskAgainError):
        ensure_answer_fits(_answers(name="Silva Seguros"))
    ensure_answer_fits(_answers(name="Silva Seguros", insurance=None))
    ensure_answer_fits(_answers(name="Silva Seguros", insurance=FACTS))


# Scenario: A saved text breaks a claim rule
def test_words_put_on_a_slide_by_hand() -> None:
    look = {
        "label": {"pt": "Cobertura total", "en": "Red tape"},
        "signature": {"name": "Sem burocracia"},
    }
    state = {STATE_FIELD_CLAIM_RULES: claim_rules_of(_profile(FACTS))}
    found = slide_violations(state, [{"slide_index": 7, "look": look}])
    assert {refused_words(each).lower() for each in found} == {
        "cobertura total",
        "sem burocracia",
    }
    assert {each.slide_index for each in found} == {7}
    assert hand_texts(None, "pt") == ()


# Scenario: The claims cannot be checked
async def test_where_the_workflows_are_read() -> None:
    app = FastAPI()
    assert read_workflow_states(app) is None
    app.state.carousel_checkpointer = MemorySaver()
    states = read_workflow_states(app)
    assert states is not None
    assert app.state.company_workflow_states is states
    assert not await states("00000000-0000-4000-8000-000000000000")
