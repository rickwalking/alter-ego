"""Unit tests for the carousel repair projection mapping.

Gherkin: tests/features/carousel_deterministic_repair.feature and
tests/features/slide_edit_keeps_notes_ae0699.feature
"""

from __future__ import annotations

from uuid import UUID, uuid4

import pytest

from rag_backend.application.services.carousel.carousel_repair_projection import (
    apply_localized_to_slides,
    localized_from_slides,
)
from rag_backend.domain.models.carousel import CarouselSlide


class _RecordingRepo:
    """Minimal repo double capturing ``update_slide`` writes."""

    def __init__(self) -> None:
        self.updated: list[CarouselSlide] = []

    async def update_slide(self, slide: CarouselSlide) -> None:
        self.updated.append(slide)


def _slide(project_id: UUID, *, heading: str, body: str) -> CarouselSlide:
    return CarouselSlide(
        project_id=project_id,
        slide_number=4,
        slide_type="content",
        heading=heading,
        body=body,
        extras={"translation_en": {"heading": "EN heading", "body": "EN body"}},
    )


class TestLocalizedFromSlides:
    """Projection rows reconstruct canonical localized records."""

    def test_maps_heading_body_and_translation(self) -> None:
        slide = _slide(uuid4(), heading="Titulo", body="Corpo")
        localized = localized_from_slides([slide])
        assert localized[0]["slide_index"] == 4
        assert localized[0]["presentation_pt"]["heading"] == "Titulo"
        assert localized[0]["presentation_pt"]["body"] == "Corpo"
        assert localized[0]["presentation_en"]["heading"] == "EN heading"


class TestApplyLocalizedToSlides:
    """Repaired records are written back to the matching projection rows."""

    @pytest.mark.asyncio
    async def test_overwrites_matching_row_copy(self) -> None:
        repo = _RecordingRepo()
        slide = _slide(uuid4(), heading="old", body="stale")
        repaired = [
            {
                "slide_index": 4,
                "slide_type": "content",
                "presentation_pt": {
                    "slide_type": "content",
                    "heading": "Novo titulo",
                    "body": "Novo corpo limpo.",
                },
                "presentation_en": {
                    "slide_type": "content",
                    "heading": "New title",
                    "body": "New clean body.",
                },
            }
        ]
        updated = await apply_localized_to_slides(repo, [slide], repaired)
        assert updated == (4,)
        assert slide.heading == "Novo titulo"
        assert slide.body == "Novo corpo limpo."
        assert repo.updated == [slide]

    @pytest.mark.asyncio
    async def test_skips_rows_without_a_repaired_record(self) -> None:
        repo = _RecordingRepo()
        slide = _slide(uuid4(), heading="keep", body="keep")
        updated = await apply_localized_to_slides(repo, [slide], [])
        assert updated == ()
        assert repo.updated == []
        assert slide.heading == "keep"

    @pytest.mark.asyncio
    async def test_a_slide_without_english_is_given_none(self) -> None:
        """Scenario: A missing English body without cards is still reported."""
        slide = _slide(uuid4(), heading="old", body="same")
        slide.extras = None
        record = localized_from_slides([slide])[0]
        edited = {**record, "presentation_pt": {"heading": "new", "body": "same"}}
        updated = await apply_localized_to_slides(_RecordingRepo(), [slide], [edited])
        assert updated == (4,)
        assert (slide.heading, slide.body, slide.extras) == ("new", "same", None)

    @pytest.mark.asyncio
    async def test_a_text_edit_keeps_every_other_extra(self) -> None:
        """Scenario: An edited slide keeps its notes and image prompt."""
        slide = _slide(uuid4(), heading="old", body="old body")
        kept = {"features": [{"title": "A", "body": "B"}], "content_kind": "features"}
        slide.extras = {
            **kept,
            "citation": {"source_id": "S1", "label": "Lei"},
            "unknown": 1,
            "translation_en": {**kept, "heading": "EN", "body": "EN body"},
        }
        record = localized_from_slides([slide])[0]
        edited = {
            **record,
            "presentation_en": {**kept, "heading": "EN new", "body": ""},
        }
        before = dict(slide.extras)
        await apply_localized_to_slides(_RecordingRepo(), [slide], [edited])
        assert (slide.heading, slide.body) == ("old", "old body")
        assert slide.extras == {
            **before,
            "translation_en": {**kept, "heading": "EN new", "body": ""},
        }
