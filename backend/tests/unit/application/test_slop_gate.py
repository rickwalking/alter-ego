"""The slop gate on a carousel's workflow: report, repair loop and approvals.

Gherkin: tests/features/slop_gate.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest

from rag_backend.application.services.carousel.claims_gate import (
    add_claims,
    cited_passages,
    claims_block_approval,
    post_violations,
    slide_violations,
    without_refused_labels,
)
from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.application.services.carousel.content_gate_repair import (
    FieldRepairRequest,
)
from rag_backend.application.services.carousel.content_gate_repair_flow import (
    GateRepairContext,
    gate_violation_note,
    repair_blocked_content_gate,
)
from rag_backend.application.services.carousel.editorial_workflow_service_helpers import (
    validate_content_approve_presentation,
)
from rag_backend.application.services.carousel.revision_scope import blocked_slides
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PRESENTATION_VALIDATION_BLOCKED,
)
from rag_backend.domain.constants.content_gate_repair import GATE_REPAIR_MAX_ROUNDS
from rag_backend.domain.constants.slop_rules import COPY_FIXES
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.modules.business_profile import BusinessProfile, deployed_profile
from tests.support.etiqueta_deck import export_configs, reference_slides
from tests.support.insurance_deployment import serve_insurance

_CLICHE = "Proteja quem você ama"
_BODY = "A indicação é livre e, em regra, pode mudar depois."
_VALID = {
    "validation_status": "valid",
    "validated_at": "2026-12-22T00:00:00Z",
    "blocking": False,
    "violations": [],
}


@pytest.fixture
def profile(monkeypatch: pytest.MonkeyPatch) -> BusinessProfile:
    serve_insurance(monkeypatch)
    return deployed_profile()


def _slide(heading: str, body: str = _BODY, index: int = 3) -> dict[str, object]:
    return {
        "slide_index": index,
        "slide_type": "content",
        "presentation_pt": {
            "slide_type": "content",
            "icon_name": "eye",
            "heading": heading,
            "body": body,
        },
        "presentation_en": {
            "slide_type": "content",
            "icon_name": "eye",
            "heading": "Protect it",
            "body": "The choice is free.",
        },
    }


def _state(profile: BusinessProfile, *slides: dict[str, object]) -> dict[str, object]:
    policy = ClaimsPolicy(profile)
    return {
        "project_id": "p",
        "current_phase": "content",
        "brief": {
            "topic": "Quem recebe o seguro de vida",
            "sources": policy.with_own_sources([]),
        },
        "localized_slides": list(slides),
        "presentation_validation": dict(_VALID),
        **policy.state_fields(),
    }


def _without_claims(profile: BusinessProfile) -> BusinessProfile:
    gates = profile.gates.model_copy(update={"compliance": "none"})
    return profile.model_copy(update={"gates": gates})


def _found(
    profile: BusinessProfile, slide: dict[str, object]
) -> list[tuple[str, str | None, str | None]]:
    state = _state(profile, slide)
    return [
        (each.code, each.locale, each.field)
        for each in slide_violations(state, [slide])
    ]


class _Rewriter:
    """Answers every asked field by language and remembers what it was asked."""

    def __init__(self, text: str, english: str = "Anyone can be named.") -> None:
        self.text = {"pt": text, "en": english}
        self.requests: list[FieldRepairRequest] = []

    async def repair(self, request: FieldRepairRequest) -> dict[str, str]:
        self.requests.append(request)
        return {
            target.target_id: self.text[target.locale] for target in request.targets
        }


async def _repaired(state: dict[str, object], rewriter: _Rewriter) -> dict[str, object]:
    updates = await repair_blocked_content_gate(state, {}, GateRepairContext(rewriter))
    add_claims(state, updates)
    return {**state, **updates}


# Scenario: Sector cliché
def test_a_cliche_blocks_and_is_quoted(profile: BusinessProfile) -> None:
    slide = _slide(_CLICHE)
    state = _state(profile, slide)
    [violation] = [
        each for each in slide_violations(state, [slide]) if each.locale == "pt"
    ][:1]
    assert (violation.code, violation.slide_index) == ("slop_cliche", 3)
    assert '"proteja quem você ama"' in violation.message
    assert COPY_FIXES["slop_cliche"] in violation.message
    with pytest.raises(ValueError, match=ERR_PRESENTATION_VALIDATION_BLOCKED):
        validate_content_approve_presentation(state)


# Scenario: Every copy rule fires
@pytest.mark.parametrize(
    ("code", "heading", "body", "field"),
    [
        ("slop_cliche", "Quem recebe", "Seguro sem burocracia.", "body"),
        ("slop_stock_phrase", "O seguro nos dias de hoje", _BODY, "heading"),
        ("slop_contrast", "Quem recebe", "Não é só papel, é escolha.", "body"),
        ("slop_triad", "Quem recebe", "Simples. Rápido. Seguro.", "body"),
    ],
)
def test_each_rule_names_the_field(
    profile: BusinessProfile, code: str, heading: str, body: str, field: str
) -> None:
    assert _found(profile, _slide(heading, body)) == [(code, "pt", field)]


def test_a_known_empty_heading_blocks_in_each_language(
    profile: BusinessProfile,
) -> None:
    slide = _slide("Um passo de cada vez")
    cast(dict[str, object], slide["presentation_en"])["heading"] = "Now what?"
    assert _found(profile, slide) == [
        ("slop_generic_heading", "pt", "heading"),
        ("slop_generic_heading", "en", "heading"),
    ]


# Scenario: A heading without a word of the subject
def test_an_off_topic_heading_only_warns(profile: BusinessProfile) -> None:
    slide = _slide("Peça por e-mail")
    state = _state(profile, slide)
    assert _found(profile, slide) == [("slop_heading_off_topic", "pt", "heading")]
    assert not claims_block_approval(state)
    updates: dict[str, object] = {}
    add_claims(state, updates)
    report = cast(Mapping[str, object], updates["presentation_validation"])
    assert (report["blocking"], len(cast(list[object], report["violations"]))) == (
        False,
        1,
    )


# Scenario: A revision is told what is generic
def test_a_revision_names_the_phrase_and_the_slide(profile: BusinessProfile) -> None:
    slides = [_slide("Quem recebe", "Seguro sem burocracia.", index=2)]
    state = _state(profile, slides[0], _slide("Quem recebe"))
    note = gate_violation_note(state)
    assert note is not None
    assert "Slide 2" in note and "sem burocracia" in note
    assert "Slide 3" not in note
    assert blocked_slides(state) == {2}


@pytest.mark.parametrize("kind", ["summary", "closing", "cta"])
def test_a_closing_heading_may_be_plain(profile: BusinessProfile, kind: str) -> None:
    assert _found(profile, {**_slide("Um passo de cada vez"), "slide_type": kind}) == []


def test_a_list_item_is_checked(profile: BusinessProfile) -> None:
    slide = _slide("Quem recebe")
    payload = cast(dict[str, object], slide["presentation_pt"])
    payload["features"] = [{"title": "Cobertura", "body": "Seguro sem burocracia."}]
    assert _found(profile, slide) == [("slop_cliche", "pt", "features[0].body")]


# Scenario: Ordinary wording is left alone
def test_a_later_heading_may_pick_up_the_opening(profile: BusinessProfile) -> None:
    first = _slide("O crachá e o seguro", index=1)
    later = _slide("Trocou o crachá?", index=2)
    state = _state(profile, first, later)
    assert slide_violations(state, [first, later]) == []
    generic = _slide("Um passo de cada vez", index=1)
    found = slide_violations(state, [generic, later])
    assert {each.slide_index for each in found} == {1, 2}


# Scenario: The reference deck has no slop
@pytest.mark.parametrize("key", ["presentation_pt", "presentation_en"])
def test_the_reference_deck_has_no_generic_copy(
    profile: BusinessProfile, key: str
) -> None:
    deck: list[dict[str, object]] = [
        {
            "slide_index": slide.slide_number,
            "slide_type": slide.slide_type,
            key: {
                "heading": slide.heading,
                "body": slide.body,
                "summary_points": slide.summary_points or [],
            },
            "visual": slide.visual,
            "citation": slide.citation,
        }
        for slide in reference_slides()
    ]
    assert slide_violations(_state(profile, *deck), deck) == []


# Scenario: A generic phrase is rewritten
async def test_the_repair_loop_rewrites_the_phrase(profile: BusinessProfile) -> None:
    state = _state(profile, _slide("Quem recebe", "Seguro sem burocracia."))
    rewriter = _Rewriter(_BODY)
    repaired = await _repaired(state, rewriter)
    first, second = rewriter.requests
    [target] = first.targets
    assert (target.target_id, target.max_characters is not None) == ("3:pt:body", True)
    assert "sem burocracia" in target.problems[0]
    [translated] = second.targets
    assert (translated.target_id, translated.source_text) == ("3:en:body", _BODY)
    assert "Anyone can be named." in str(repaired["localized_slides"])
    assert not claims_block_approval(repaired)
    validate_content_approve_presentation(repaired)


# Scenario: The translation follows a rewritten phrase
@pytest.mark.parametrize(
    "english", ["", "A lei não diz isso para você.", "The choice is free."]
)
async def test_a_translation_left_behind_blocks_both(
    profile: BusinessProfile, english: str
) -> None:
    slide = _slide("Quem recebe", "Seguro sem burocracia.")
    state = _state(profile, slide)
    rewriter = _Rewriter(_BODY, english)
    repaired = await _repaired(state, rewriter)
    assert len(rewriter.requests) == GATE_REPAIR_MAX_ROUNDS
    assert repaired["localized_slides"] == [slide]
    assert claims_block_approval(repaired)


class _Scripted:
    """Answers with the next text of each language."""

    def __init__(self, **texts: list[str]) -> None:
        self.texts = texts

    async def repair(self, request: FieldRepairRequest) -> dict[str, str]:
        return {
            target.target_id: self.texts[target.locale].pop(0)
            for target in request.targets
        }


# Scenario: The translation follows a rewritten phrase
async def test_english_follows_the_last_portuguese(profile: BusinessProfile) -> None:
    state = _state(profile, _slide("Quem recebe", "Seguro sem burocracia."))
    model = _Scripted(
        pt=["A regra é longa. " * 30, _BODY],
        en=["The long rule.", "The choice is free and can change."],
    )
    updates = await repair_blocked_content_gate(state, {}, GateRepairContext(model))
    assert "The choice is free and can change." in str(updates["localized_slides"])
    assert "The long rule." not in str(updates["localized_slides"])


# Scenario: The translation follows a rewritten phrase
async def test_a_late_fix_goes_back_to_the_original_pair(
    profile: BusinessProfile,
) -> None:
    slide = _slide("Quem recebe", "Seguro sem burocracia.")
    state = _state(profile, slide)
    model = _Scripted(
        pt=["Tudo sem burocracia.", "Mais sem burocracia.", _BODY],
        en=["All of it is easy.", "Even more is easy."],
    )
    updates = await repair_blocked_content_gate(state, {}, GateRepairContext(model))
    assert {**state, **updates}["localized_slides"] == [slide]


# Scenario: Repairs run out
async def test_a_stubborn_phrase_leaves_the_deck_blocked(
    profile: BusinessProfile,
) -> None:
    state = _state(profile, _slide("Quem recebe", "Seguro sem burocracia."))
    rewriter = _Rewriter("Um seguro sem burocracia, de novo.")
    repaired = await _repaired(state, rewriter)
    assert 1 <= len(rewriter.requests) <= GATE_REPAIR_MAX_ROUNDS
    report = cast(Mapping[str, object], repaired["presentation_validation"])
    assert report["blocking"] is True
    assert "slop_cliche" in str(report["violations"])
    with pytest.raises(ValueError, match=ERR_PRESENTATION_VALIDATION_BLOCKED):
        validate_content_approve_presentation(repaired)


# Scenario: A refused label is dropped
def test_a_generic_label_never_reaches_the_slide(profile: BusinessProfile) -> None:
    label = {"pt": "sem burocracia", "en": "easy"}
    slide: dict[str, object] = {"visual": {"object": "keys", "labels": [label]}}
    [kept] = without_refused_labels(_state(profile), [slide])
    assert kept["visual"] == {"object": "keys", "labels": []}


# Scenario: The slop gate without claim rules
def test_the_gate_works_without_compliance_rules(profile: BusinessProfile) -> None:
    plain = _without_claims(profile)
    promise = "A seguradora paga todos os sinistros."
    assert _found(plain, _slide("Quem recebe", promise)) == []
    assert _found(profile, _slide("Quem recebe", promise)) != []
    assert _found(plain, _slide("Quem recebe", "Seguro sem burocracia.")) != []
    state = {**_state(plain, _slide("Quem recebe")), "caption": promise}
    assert post_violations(state) == []
    [banned] = post_violations({**state, "caption": "Seguro sem burocracia."})
    assert (banned.code, banned.field) == ("slop_cliche", "caption")
    assert cited_passages(state, [_slide("Quem recebe")]) == ""


# Scenario: The personal profile is exempt
async def test_the_personal_profile_never_runs_the_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_: object) -> list[SlideValidationViolation]:
        raise AssertionError

    monkeypatch.setattr(
        "rag_backend.application.services.carousel.slop_gate._in_fields", refuse
    )
    personal = deployed_profile()
    assert personal.gates.slop == "off"
    assert ClaimsPolicy(personal).state_fields() == {}
    state = _state(personal, _slide(_CLICHE))
    rewriter = _Rewriter(_BODY)
    assert (
        await repair_blocked_content_gate(state, {}, GateRepairContext(rewriter)) == {}
    )
    updates = dict(state)
    add_claims(state, updates)
    assert updates == state
    assert rewriter.requests == []


# Scenario: The personal profile is exempt
async def test_the_personal_export_has_no_slop_gate(tmp_path: Path) -> None:
    personal = CarouselProject(topic="t", audience="a", niche="n")
    configs = await export_configs(personal, tmp_path)
    assert [(each.template, each.slop_colors) for each in configs] == [
        ("neon_shell", ()),
        ("neon_shell", ()),
    ]
