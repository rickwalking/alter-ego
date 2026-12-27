"""The educational mode: its contract, citations and gate.

Gherkin: tests/features/educational_mode.feature
"""

from __future__ import annotations

import json
from dataclasses import asdict
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from rag_backend.application.services.carousel.artifact_build_types import (
    compute_slides_fingerprint,
    sha256_text,
)
from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    SlideDataFromDraftInput,
    _slide_data_from_draft,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    build_localized_slides,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
    generate_outline_for_mode,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_policy_range import (
    expand_policy_for_count,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    merge_localized_slide_edits,
)
from rag_backend.application.services.carousel.presentation_review_pipeline import (
    validate_localized_slides,
)
from rag_backend.application.services.carousel.types import (
    pack_extras,
    slides_data_for_language,
    unpack_extras,
)
from rag_backend.domain.citations import clean_citation
from rag_backend.domain.models import CarouselSlide

_VERSION = "educational_v1"
_EIGHT = ("hook", "overview", "rule", "rule", "rule", "twist", "save", "cta")
_SEVEN = ("hook", "overview", "rule", "rule", "rule", "save", "cta")
_CITATION = {"source_id": "S1", "label": "Lei 15.040/2024, art. 113"}
_CODE = "citation_missing"
_ITEMS = [
    {"icon_name": "target", "title": f"Item {n}", "body": "Confira na apólice."}
    for n in range(3)
]


def _brief(count: int = 8) -> ContentModeBrief:
    policy = expand_policy_for_count(load_presentation_policy(_VERSION), count)
    return ContentModeBrief(content_mode="educational", policy=policy)


def _raw_outline(citation: dict[str, str] | None = None) -> list[dict[str, object]]:
    return [
        {
            "title": f"Título {number}",
            "key_points": ["Ponto"],
            "role": "news",
            "citation": dict(citation or _CITATION),
        }
        for number in range(1, 9)
    ]


async def _outline(raw: list[dict[str, object]]) -> tuple[list[dict], MagicMock]:
    agent = MagicMock(
        generate_outline_for=AsyncMock(return_value=raw),
        radar_hook_candidates=AsyncMock(return_value=["Quem recebe?"]),
    )
    request = ModeOutlineRequest(
        workflow_input=EditorialWorkflowStartInput(
            topic="Quem recebe o seguro",
            audience="Adultos",
            brief="Beneficiário",
            sources=[{"content": "Art. 113 da lei."}],
        ),
        brief=_brief(),
    )
    return await generate_outline_for_mode(agent, request), agent


def _codes(slides: list[dict[str, object]], version: str) -> list[tuple[str, int]]:
    report = validate_localized_slides(slides, policy_version=version)
    return [
        (violation.severity, violation.slide_index or 0)
        for violation in report.violations
        if violation.code == _CODE
    ]


def _row(extras: dict[str, object] | None = None) -> CarouselSlide:
    return CarouselSlide(
        project_id=uuid4(),
        slide_number=3,
        slide_type="content",
        heading="Quem recebe",
        body="O beneficiário indicado.",
        extras=extras,
    )


# Scenario: Explain a rule
async def test_the_outline_follows_the_contract_and_keeps_citations() -> None:
    outline, agent = await _outline(_raw_outline())

    assert tuple(slide["role"] for slide in outline) == _EIGHT
    assert all(slide["citation"] == _CITATION for slide in outline)
    sent = agent.generate_outline_for.await_args.args[0]
    assert sent.sources == ["[S1] Art. 113 da lei."]


# Scenario: Seven or eight slides
@pytest.mark.parametrize(("count", "roles"), [(7, _SEVEN), (8, _EIGHT)])
def test_the_contract_sizes_to_seven_or_eight(
    count: int, roles: tuple[str, ...]
) -> None:
    policy = _brief(count).policy
    assert tuple(slide.role for slide in policy.slides) == roles
    assert policy.artwork_slides == ()
    assert load_presentation_policy(_VERSION).slide_range.default == 8


# Scenario: Rule without a source
async def test_a_rule_without_a_source_blocks_the_deck() -> None:
    outline, _agent = await _outline(_raw_outline())
    slides = build_localized_slides(outline)
    assert _codes(slides, _VERSION) == []

    del slides[3]["citation"]
    assert _codes(slides, _VERSION) == [("blocker", 4)]
    assert validate_localized_slides(slides, policy_version=_VERSION).blocking


# Scenario: Rule without a source
def test_only_slides_that_state_a_rule_need_one() -> None:
    bare = [{"slide_index": n, "slide_type": "content"} for n in range(1, 9)]
    assert [index for _, index in _codes(bare, _VERSION)] == [3, 4, 5, 6]
    assert [index for _, index in _codes(bare[:7], _VERSION)] == [3, 4, 5]


# Scenario: Rule without a source
@pytest.mark.parametrize(
    "raw",
    [
        None,
        "S1",
        {},
        {"source_id": "S1"},
        {"label": "Lei"},
        {"source_id": " ", "label": "Lei"},
        {"source_id": "S1", "label": "  "},
        {"source_id": 1, "label": "Lei"},
        {"source_id": "S1", "label": "x" * 61},
    ],
)
def test_an_incomplete_citation_is_none(raw: object) -> None:
    assert clean_citation(raw) is None


# Scenario: A source that was never given
@pytest.mark.parametrize("source_id", ["S2", "S0", "Lei"])
async def test_an_unknown_source_is_dropped(source_id: str) -> None:
    raw = _raw_outline({"source_id": source_id, "label": "Lei"})
    outline, _agent = await _outline(raw)
    assert not any("citation" in slide for slide in outline)
    slides = build_localized_slides(outline)
    assert [index for _, index in _codes(slides, _VERSION)] == [3, 4, 5, 6]


# Scenario: Locale parity
async def test_both_languages_share_roles_items_and_citations() -> None:
    outline, _agent = await _outline(_raw_outline())
    outline[1]["summary_points"] = _ITEMS
    english = {2: {"heading": "Overview", "body": "", "summary_points": _ITEMS}}
    record = build_localized_slides(outline, translations_en=english)[1]
    assert record["citation"] == _CITATION
    assert len(record["presentation_pt"]["summary_points"]) == 3
    assert len(record["presentation_en"]["summary_points"]) == 3

    data = _slide_data_from_draft(
        SlideDataFromDraftInput(
            draft=record, slide_number=2, slide_type="summary", translations_en={}
        )
    )
    assert slides_data_for_language([data], "en")[0].citation == _CITATION
    assert slides_data_for_language([data], "pt")[0].citation == _CITATION


# Scenario: The citation survives storage
def test_the_citation_survives_storage_and_an_edit() -> None:
    row = _row({"citation": _CITATION})
    assert pack_extras(unpack_extras(row)) == {
        **(pack_extras(unpack_extras(_row())) or {}),
        "citation": _CITATION,
    }
    record = localized_from_slides([row])[0]
    edit = {"slide_index": 3, "presentation_pt": {"heading": "Novo", "body": "Texto."}}
    assert merge_localized_slide_edits([record], [edit])[0]["citation"] == _CITATION


# Scenario: Other decks do not need citations
@pytest.mark.parametrize(
    ("version", "count"),
    [("hero_lower_third_v4", 8), ("pov_hook_v1", 9), ("hero_lower_third_v3", 7)],
)
def test_other_contracts_ask_for_no_citation(version: str, count: int) -> None:
    bare = [{"slide_index": n, "slide_type": "content"} for n in range(1, count + 1)]
    assert _codes(bare, version) == []


# Scenario: Other decks do not need citations
def test_a_slide_without_a_citation_keeps_its_fingerprint() -> None:
    row = _row({"tldr_strip": "Resumo"})
    extras = asdict(unpack_extras(row))
    assert extras.pop("citation") is None
    assert extras.pop("visual") is None
    assert extras.pop("text_sizes") is None
    assert extras.pop("look") is None
    before = [
        {
            "slide_number": 3,
            "slide_type": "content",
            "heading": row.heading,
            "body": row.body,
            "extras": extras,
        }
    ]
    canonical = json.dumps(before, sort_keys=True, separators=(",", ":"))
    assert compute_slides_fingerprint([row]) == sha256_text(canonical)
    cited = _row({"tldr_strip": "Resumo", "citation": _CITATION})
    assert compute_slides_fingerprint([cited]) != compute_slides_fingerprint([row])
