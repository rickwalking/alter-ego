"""The review says what a company's slides draw, and which one needs a source.

Gherkin: tests/features/review_as_drawn_ae0706.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.api.routes.carousels.editorial_workflow_routes_layouts import (
    apply_checklist_slides,
)
from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowStateResponse
from rag_backend.application.services.carousel.claims_gate import (
    add_claims,
    claims_block_approval,
)
from rag_backend.application.services.carousel.claims_policy import claim_rules_of
from rag_backend.domain.life_insurance_claims import SlideClaims, law_without_source
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import deployed_profile
from tests.support.etiqueta_deck import etiqueta_project, page_for, reference_slides
from tests.support.insurance_deployment import insurance_project, serve_insurance

_SOURCE = "Lei 15.040/2024, arts. 113 e 115"
_CITED = {"citation": {"source_id": "S1", "label": _SOURCE}}
_LAW = "A lei separa o capital da herança."
_LAW_TEXT = "LEI Nº 15.040, DE 2024. Art. 113. O beneficiário. Art. 115. Metade."


def _response(*drafts: dict[str, object]) -> EditorialWorkflowStateResponse:
    return EditorialWorkflowStateResponse(
        project_id="p",
        current_phase="content",
        phase_status="awaiting_human",
        slide_drafts=list(drafts),
    )


_DECK = (
    {"slide_index": 1, "slide_type": "intro"},
    {"slide_index": 2, "slide_type": "summary", **_CITED},
    {"slide_index": 8, "slide_type": "cta"},
)


# Scenario: The review shows the sentence of the last slide
# Scenario: The review shows the source a slide names
def test_a_company_reads_what_is_drawn(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)
    drawn = apply_checklist_slides(_response(*_DECK), insurance_project()).drawn_slides
    summary, last = drawn
    assert (summary.slide_index, summary.source, summary.sentence_pt) == (
        2,
        _SOURCE,
        "",
    )
    assert (last.slide_index, last.source) == (8, "")
    assert "para entender a sua apólice" in last.sentence_pt
    assert last.sentence_en
    assert last.sentence_en != last.sentence_pt


# Scenario: The review shows the source a slide names
def test_a_slide_with_points_draws_its_source(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)
    slides = [
        replace(each, citation=_CITED["citation"]) if each.summary_points else each
        for each in reference_slides()
    ]
    with_points = sum(1 for each in slides if each.summary_points)
    assert with_points
    page = page_for(etiqueta_project(), slides, "pt")
    assert page.count(f"<span>{_SOURCE}</span>") == with_points


# Scenario: A personal carousel is reviewed as before
def test_a_personal_review_is_unchanged() -> None:
    personal = CarouselProject(topic="t", audience="a", niche="n")
    shown = apply_checklist_slides(_response(*_DECK), personal)
    assert "drawn_slides" not in shown.model_dump()


def _state(slide: dict[str, object]) -> dict[str, object]:
    return {
        "current_phase": "content",
        "claim_rules": claim_rules_of(deployed_profile()),
        "brief": {"sources": [{"content": _LAW_TEXT}]},
        "presentation_validation": {"blocking": False, "violations": []},
        "localized_slides": [{"slide_index": 2, **slide}],
    }


def _warnings(slide: dict[str, object]) -> list[tuple[object, object]]:
    state = _state(slide)
    updates: dict[str, object] = {}
    add_claims(state, updates)
    assert not claims_block_approval({**state, **updates})
    report = updates["presentation_validation"]
    assert isinstance(report, dict)
    assert report["blocking"] is False
    return [
        (each["slide_index"], each["severity"])
        for each in report["violations"]
        if each["code"] == "claim_law_unsourced"
    ]


# Scenario: A law without a source is pointed out
# Scenario: A slide that names its source has no warning
def test_the_content_step_warns_of_a_law_without_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    law = {"presentation_pt": {"heading": "Quem recebe", "body": _LAW}}
    plain = {
        "presentation_pt": {"heading": "Quem recebe", "body": "Quem você indicou."}
    }
    assert _warnings(law) == [(2, "warning")]
    assert _warnings({**law, **_CITED}) == []
    assert _warnings(plain) == []


@pytest.mark.parametrize(
    ("text", "states_law"),
    [
        (_LAW, True),
        ("Pela <strong>lei</strong>, metade é do cônjuge.", True),
        ("Veja o que diz o art. 115.", True),
        ("O Código Civil trata disso.", True),
        ("O beneficiário é legalmente definido.", True),
        ("O art. 12 da sua apólice descreve a cobertura.", False),
        ("O art. 12 da apólice repete o Código Civil.", True),
        ("Leia a apólice e guarde a carta.", False),
        ("O parente mais próximo pode ajudar.", False),
        ("Um código de acesso abre o arquivo.", False),
    ],
)
def test_what_counts_as_stating_a_law(text: str, states_law: bool) -> None:
    assert (law_without_source(SlideClaims((text,))) is not None) is states_law
