"""The starter kit's text, its topics and its approval.

Gherkin: tests/features/profile_starter_kit.feature
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
import yaml

from rag_backend.application.services.carousel.types import SlideData
from rag_backend.domain.life_insurance_claims import SlideClaims, claim_findings
from rag_backend.modules.business_profile import (
    BusinessProfileError,
    approval_state,
    review_hash,
    review_text,
)
from rag_backend.modules.business_profile.application.starter_review import (
    StarterMaterial,
    check_approval_to_publish,
    check_topics,
)
from rag_backend.modules.business_profile.domain.models import (
    ApprovalState,
    ReferenceSlide,
    StarterApproval,
    TopicPassage,
)
from rag_backend.modules.business_profile.infrastructure.starter_kit_files import (
    STARTER_KITS_DIR,
    load_starter_kit,
    starter_material,
)
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    YamlBusinessProfileRepository,
)
from tests.support.etiqueta_deck import reference_slides
from tests.unit.modules.business_profile.profile_support import (
    INSURANCE_KEY,
    set_field,
)

pytestmark = pytest.mark.unit

_ROLE = "Responsável técnico"
_SECRET = "sk-" + "a" * 24


@pytest.fixture
def material() -> StarterMaterial:
    found = starter_material(YamlBusinessProfileRepository().get(INSURANCE_KEY))
    assert found is not None
    return found


def _approved(material: StarterMaterial) -> StarterMaterial:
    approval = StarterApproval(
        role=_ROLE, approved_on=date(2027, 1, 15), review_hash=review_hash(material)
    )
    return replace(material, kit=material.kit.model_copy(update={"approval": approval}))


def _with_passages(
    material: StarterMaterial, *passages: TopicPassage
) -> StarterMaterial:
    first, *others = material.kit.topics
    topic = first.model_copy(update={"passages": passages})
    kit = material.kit.model_copy(update={"topics": (topic, *others)})
    return replace(material, kit=kit)


def _publishing(material: StarterMaterial) -> StarterMaterial:
    profile = material.profile
    publication = profile.publication.model_copy(update={"enabled": True})
    identity = profile.identity.model_copy(update={"broker_registration": "123456"})
    enabled = profile.model_copy(
        update={"publication": publication, "identity": identity}
    )
    return replace(material, profile=enabled)


def test_every_shipped_topic_has_its_passages(material: StarterMaterial) -> None:
    check_topics(material)
    assert len(material.kit.topics) == 8


def test_the_samples_break_no_claim_rule(material: StarterMaterial) -> None:
    assert material.profile.persona is not None
    forbidden = list(material.profile.persona.forbidden_phrases)
    for sample in material.kit.writing_samples:
        claims = SlideClaims((sample,))
        assert claim_findings(claims, material.parts, forbidden) == [], sample


def _wording(slide: SlideData) -> ReferenceSlide:
    points = [
        ": ".join(part for part in (each["title"], each["body"]) if part)
        for each in slide.summary_points or []
    ]
    labels = (slide.visual or {}).get("labels", [])
    return ReferenceSlide(
        title=slide.heading,
        body=slide.body or None,
        points=tuple(points),
        labels=tuple(each["pt"] for each in labels),
        source=(slide.citation or {}).get("label"),
    )


def test_the_deck_to_approve_is_the_one_the_tests_render(
    material: StarterMaterial,
) -> None:
    *approved, last = material.kit.reference_deck
    rendered = [_wording(each) for each in reference_slides()]
    signed = last.model_copy(update={"title": last.title.rstrip(".")})
    assert [*approved, signed] == rendered


# Scenario: Topic without a source
@pytest.mark.parametrize(
    "passages",
    [
        (),
        (TopicPassage(part="seguros sobre a vida", label="Lei 15.040/2024, art. 86"),),
        (TopicPassage(part="seguros de carro", label="Lei 15.040/2024, art. 115"),),
    ],
    ids=["none", "article elsewhere", "unknown part"],
)
def test_topic_without_a_source_is_named(
    material: StarterMaterial, passages: tuple[TopicPassage, ...]
) -> None:
    broken = _with_passages(material, *passages)
    with pytest.raises(BusinessProfileError, match="Seguro sem beneficiário"):
        review_text(broken)


def test_the_review_text_holds_everything_to_approve(material: StarterMaterial) -> None:
    text = review_text(material)
    kit, profile = material.kit, material.profile
    assert profile.persona is not None
    assert profile.gates.footer_disclaimer is not None
    expected = [
        *kit.writing_samples,
        *profile.persona.forbidden_phrases,
        *(each.question for each in kit.topics),
        *(each.body for each in kit.reference_deck if each.body),
        *(label for each in kit.reference_deck for label in each.labels),
        *(each.description for each in kit.rubric.criteria),
        profile.gates.footer_disclaimer.pt,
        profile.editorial.cta.pt.send,
        "Siga @segurosdevida.demo para entender a sua apólice.",
        *(each.guidance for each in kit.rubric.criteria),
        "Art. 88. A mora da seguradora fará incidir multa de 2%",
        "conforme disposto nos arts. 86 e 87 desta Lei.",
        "Art. 115. Na falta de indicação do beneficiário",
    ]
    assert [each for each in expected if each not in text] == []


def test_nobody_approved_the_shipped_text_yet(material: StarterMaterial) -> None:
    assert approval_state(material) is ApprovalState.MISSING


# Scenario: Approved text changes
def test_a_changed_sample_makes_the_approval_outdated(
    material: StarterMaterial,
) -> None:
    approved = _approved(material)
    assert approval_state(approved) is ApprovalState.CURRENT
    samples = (*approved.kit.writing_samples[:-1], "Outro texto.")
    changed = approved.kit.model_copy(update={"writing_samples": samples})
    state = approval_state(replace(approved, kit=changed))
    assert state is ApprovalState.OUTDATED


# Scenario: Approved text changes
@pytest.mark.parametrize("path", ["guidance", "min_threshold", "weight"])
def test_a_changed_quality_rule_makes_the_approval_outdated(
    material: StarterMaterial, path: str
) -> None:
    approved = _approved(material)
    rubric = approved.kit.rubric
    first, *others = rubric.criteria
    changed = first.model_copy(update={path: "Outra." if path == "guidance" else 0.9})
    updated = rubric.model_copy(update={"criteria": (changed, *others)})
    kit = approved.kit.model_copy(update={"rubric": updated})
    assert approval_state(replace(approved, kit=kit)) is ApprovalState.OUTDATED


# Scenario: Approved text changes
def test_a_changed_law_makes_the_approval_outdated(material: StarterMaterial) -> None:
    approved = _approved(material)
    parts = {
        name: text.replace("multa de 2%", "multa de 9%")
        for name, text in approved.parts.items()
    }
    assert approval_state(replace(approved, parts=parts)) is ApprovalState.OUTDATED


# Scenario: Publishing without approval
def test_publishing_needs_the_current_approval(material: StarterMaterial) -> None:
    check_approval_to_publish(material.profile, material)
    ready = _publishing(material)
    for unapproved in (ready, None):
        with pytest.raises(BusinessProfileError, match="approval"):
            check_approval_to_publish(ready.profile, unapproved)


# Scenario: A profile with claim rules cannot be switched on by hand
def test_a_profile_with_claim_rules_cannot_be_switched_on(
    material: StarterMaterial,
) -> None:
    approved = _approved(_publishing(material))
    with pytest.raises(BusinessProfileError, match=r"checked again"):
        check_approval_to_publish(approved.profile, approved)
    unregistered = approved.profile.model_copy(
        update={"identity": material.profile.identity}
    )
    with pytest.raises(BusinessProfileError, match=r"broker_registration"):
        check_approval_to_publish(unregistered, approved)


def test_the_personal_profile_publishes_without_a_kit() -> None:
    personal = YamlBusinessProfileRepository().get("pedro")
    assert starter_material(personal) is None
    assert personal.publication.enabled
    check_approval_to_publish(personal, None)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("writing_samples", ["Só um."]),
        ("topics", []),
        ("rubric.criteria", []),
        ("persona_description", _SECRET),
        ("approval", {"role": _ROLE, "approved_on": "2027-01-15"}),
        ("profile_key", "outra-empresa"),
        ("surprise", "x"),
    ],
)
def test_bad_kit_field_is_named(tmp_path: Path, path: str, value: object) -> None:
    source = STARTER_KITS_DIR / f"{INSURANCE_KEY}.yaml"
    document = yaml.safe_load(source.read_text(encoding="utf-8"))
    set_field(document, path, value)
    target = tmp_path / source.name
    target.write_text(yaml.safe_dump(document, allow_unicode=True), encoding="utf-8")
    with pytest.raises(BusinessProfileError) as caught:
        load_starter_kit(target)
    assert caught.value.field.startswith(path)
    assert _SECRET not in str(caught.value)


@pytest.mark.parametrize(
    ("change", "reason"),
    [({"weight": 0.1}, "add up to 1"), ({"id": "plain_language"}, "its own id")],
)
def test_bad_rubric_is_refused(
    tmp_path: Path, change: dict[str, object], reason: str
) -> None:
    source = STARTER_KITS_DIR / f"{INSURANCE_KEY}.yaml"
    document = yaml.safe_load(source.read_text(encoding="utf-8"))
    document["rubric"]["criteria"][0].update(change)
    target = tmp_path / source.name
    target.write_text(yaml.safe_dump(document, allow_unicode=True), encoding="utf-8")
    with pytest.raises(BusinessProfileError, match=reason):
        load_starter_kit(target)
