"""The chosen object, from the outline to the stored slide and back.

Gherkin: tests/features/etiqueta_template.feature
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from rag_backend.agents.prompts.registry import render_scoped_prompt
from rag_backend.application.services.carousel.artifact_build_types import (
    compute_slides_fingerprint,
)
from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.editorial_distribution_persist import (
    _merged_extras,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    SlideDataFromDraftInput,
    _slide_data_from_draft,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    build_localized_slides,
)
from rag_backend.application.services.carousel.outline_normalize import (
    normalize_editorial_outline,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
    render_presentation_policy_context,
)
from rag_backend.application.services.carousel.types import (
    pack_extras,
    slides_data_for_language,
    unpack_extras,
)
from rag_backend.application.services.carousel_template.prompts import project_prompts
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models import CarouselProject, CarouselSlide
from rag_backend.domain.models.prompt_scope import PromptScope
from tests.support.etiqueta_deck import etiqueta_project, visual
from tests.support.insurance_deployment import serve_insurance
from tests.support.retail_company import RETAIL_VOICE

_VISUAL = visual("envelope", ("a seguradora", "the insurer"))
_VALUES = {
    "topic": "Troca",
    "audience": "Adultos",
    "roles": ("hook", "overview", "rule", "save", "cta"),
    "slide_count": 5,
    "locale": "pt",
    "phase": "outline",
}


def _row(extras: dict[str, object] | None = None) -> CarouselSlide:
    return CarouselSlide(
        project_id=uuid4(),
        slide_number=1,
        slide_type="content",
        heading="Avise a seguradora",
        body="O aviso vale por escrito.",
        extras=extras,
    )


# Scenario: The object survives the pipeline
def test_the_object_goes_from_the_outline_to_both_languages() -> None:
    raw = {"title": "Avise", "key_points": ["Ponto"], "role": "rule", "visual": _VISUAL}
    outline = normalize_editorial_outline([raw])
    assert outline[0]["visual"] == _VISUAL
    ready = {
        "presentation_pt": {"heading": "Avise", "body": "Por escrito."},
        "presentation_en": {"heading": "Tell them", "body": "In writing."},
    }
    for draft in (outline[0], {**outline[0], **ready}):
        record = build_localized_slides([draft])[0]
        assert record["visual"] == _VISUAL
        data = _slide_data_from_draft(
            SlideDataFromDraftInput(
                draft=record, slide_number=1, slide_type="content", translations_en={}
            )
        )
        for language in ("pt", "en"):
            assert slides_data_for_language([data], language)[0].visual == _VISUAL


# Scenario: The object survives the pipeline
def test_the_object_survives_storage_and_a_later_edit() -> None:
    row = _row({"visual": _VISUAL})
    assert (pack_extras(unpack_extras(row)) or {})["visual"] == _VISUAL
    assert localized_from_slides([row])[0]["visual"] == _VISUAL
    edited = _merged_extras({"visual": _VISUAL}, unpack_extras(_row()))
    assert (edited or {})["visual"] == _VISUAL
    chosen = visual("keys", ("Bia", "Bia"))
    fresh = _merged_extras({"visual": _VISUAL}, unpack_extras(_row({"visual": chosen})))
    assert (fresh or {})["visual"] == chosen


def test_a_new_object_makes_a_new_version_and_none_keeps_the_old_one() -> None:
    plain = compute_slides_fingerprint([_row()])
    assert compute_slides_fingerprint([_row({"visual": None})]) == plain
    assert compute_slides_fingerprint([_row({"visual": _VISUAL})]) != plain


def _outline_prompt(*, draws_objects: bool, roles: tuple[str, ...]) -> str:
    scope = PromptScope(
        pack="business/v1",
        mode="educational",
        voice=RETAIL_VOICE,
        draws_objects=draws_objects,
    )
    context = render_presentation_policy_context(
        load_presentation_policy("educational_v1")
    )
    values = {**_VALUES, "roles": roles, "presentation_policy_context": context}
    return render_scoped_prompt(scope, PromptCapability.OUTLINE, values).text


# Scenario: Objects are asked for only when the template draws them
def test_only_a_template_with_objects_asks_for_one() -> None:
    drawn = _outline_prompt(draws_objects=True, roles=_VALUES["roles"])
    assert "- envelope: envelope endereçado" in drawn
    assert drawn.count("(até ") == 12
    assert "citation, visual}" in drawn
    for line in ("Em overview, object", "Em save não há", "Em cta, object"):
        assert line in drawn
    short = _outline_prompt(draws_objects=True, roles=("hook", "rule"))
    assert "Em overview, object" not in short
    plain = _outline_prompt(draws_objects=False, roles=_VALUES["roles"])
    assert "visual" not in plain
    assert "envelope" not in plain


# Scenario: Objects are asked for only when the template draws them
def test_the_profile_decides(monkeypatch: pytest.MonkeyPatch) -> None:
    personal = CarouselProject(topic="IA", audience="Devs", niche="Tech")
    assert project_prompts(personal).draws_objects is False
    serve_insurance(monkeypatch)
    assert project_prompts(etiqueta_project()).draws_objects is True
