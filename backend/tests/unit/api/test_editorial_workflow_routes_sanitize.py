"""Unit tests for editorial workflow route sanitization.

Edited localized slides are FINAL published copy: sanitization must strip
injection-prone chars but PRESERVE case, so proper-cased headings survive and
pass ``heading_not_sentence_case_en`` validation on approve.
"""

from __future__ import annotations

from typing import cast

import pytest
from pydantic import ValidationError

from rag_backend.api.routes.carousels.editorial_workflow_routes_sanitize import (
    sanitize_structured_feedback,
)
from rag_backend.api.schemas.carousel_workflow import (
    EditorialStructuredFeedback,
    LocalizedSlideReview,
)


@pytest.mark.unit
class TestSanitizeEditedSlidesPreservesCase:
    def test_edited_slide_headings_and_bodies_keep_case(self) -> None:
        feedback = EditorialStructuredFeedback(
            edited_localized_slides=[
                LocalizedSlideReview(
                    slide_index=3,
                    slide_type="content",
                    presentation_pt={
                        "heading": "Modelos de IA e a disputa",
                        "body": "A China alcançou a fronteira com o GLM 5.2.",
                    },
                    presentation_en={
                        "heading": "AI models and the race for control",
                        "body": "China reached the frontier with GLM 5.2.",
                    },
                )
            ]
        )

        sanitized = sanitize_structured_feedback(feedback)
        assert sanitized is not None
        edited = cast(list[dict[str, object]], sanitized["edited_localized_slides"])
        slide = cast(dict[str, dict[str, str]], edited[0])

        assert slide["presentation_en"]["heading"] == (
            "AI models and the race for control"
        )
        assert slide["presentation_pt"]["heading"] == "Modelos de IA e a disputa"
        assert "GLM 5.2" in slide["presentation_en"]["body"]


@pytest.mark.unit
def test_the_sources_to_take_out_are_passed_on() -> None:
    feedback = EditorialStructuredFeedback(removed_sources=[2, 1])

    assert sanitize_structured_feedback(feedback) == {"removed_sources": [2, 1]}


@pytest.mark.unit
def test_the_pictures_to_draw_are_passed_on() -> None:
    feedback = EditorialStructuredFeedback(picture_slides=[4, 2])

    assert sanitize_structured_feedback(feedback) == {"picture_slides": [4, 2]}


@pytest.mark.unit
@pytest.mark.parametrize("sent", [[0], [1] * 51])
def test_places_no_source_can_have_are_refused(sent: list[int]) -> None:
    with pytest.raises(ValidationError):
        EditorialStructuredFeedback(removed_sources=sent)
    with pytest.raises(ValidationError):
        EditorialStructuredFeedback(picture_slides=sent)


@pytest.mark.unit
class TestSanitizeEditedSlidesMarkdownAndXss:
    """Markdown emphasis + case survive the wire; markup is inert."""

    def _sanitize_one(self, heading: str, body: str) -> dict[str, dict[str, str]]:
        from rag_backend.api.routes.carousels.editorial_workflow_routes_sanitize import (
            sanitize_edited_slides,
        )

        result = sanitize_edited_slides([
            LocalizedSlideReview(
                slide_index=1,
                slide_type="content",
                presentation_pt={"heading": heading, "body": body},
                presentation_en={"heading": heading, "body": body},
            )
        ])
        return cast(dict[str, dict[str, str]], result[0])

    def test_markdown_emphasis_and_case_survive_round_trip(self) -> None:
        slide = self._sanitize_one("**Título Importante**", "Corpo com **ênfase** ok.")
        assert slide["presentation_pt"]["heading"] == "**Título Importante**"
        assert "**ênfase**" in slide["presentation_pt"]["body"]

    def test_stored_xss_payload_is_neutralized(self) -> None:
        """Angle brackets and parens are stripped, so no tag or scheme survives."""
        slide = self._sanitize_one(
            "<img src=x onerror=alert(1)>Keep", "[x](javascript:alert(1))"
        )
        heading = slide["presentation_pt"]["heading"]
        body = slide["presentation_pt"]["body"]
        assert "<" not in heading and ">" not in heading
        assert "Keep" in heading
        assert "(" not in body and ")" not in body


def test_pasted_texts_are_cleaned() -> None:
    """Scenario: Pasted text takes the place of the link."""
    feedback = EditorialStructuredFeedback(
        pasted_texts=[
            {"position": 1, "text": " <b>Texto</b> "},
            {"position": 2, "text": "  "},
        ]
    )
    assert sanitize_structured_feedback(feedback) == {
        "pasted_texts": [{"position": 1, "text": "Texto"}]
    }
