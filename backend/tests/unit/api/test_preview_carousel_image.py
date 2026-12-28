"""Unit tests for preview_carousel_image HD fallback and filename validation.

Gherkin: tests/features/carousel_image_refinement.feature
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.responses import FileResponse
from starlette.requests import Request

from rag_backend.api.routes.carousels.preview import (
    _resolve_blog_preview_titles,
    _swipe_text_for_language,
    preview_carousel_image,
)
from rag_backend.domain.constants.blog_language import (
    BLOG_LANGUAGE_EN,
    CAROUSEL_SWIPE_TEXT_EN,
    CAROUSEL_SWIPE_TEXT_PT,
)
from rag_backend.domain.models import CarouselProject, User
from rag_backend.domain.models.user import UserRole


def _mock_request() -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/api/carousels/test/preview/images/slide_1.jpg",
        "headers": [],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("127.0.0.1", 12345),
    }
    return Request(scope)


@pytest.mark.unit
class TestPreviewCarouselImageFallback:
    """HD → standard → hero fallback chain."""

    async def _call_endpoint(
        self, tmp_path: Path, filename: str = "slide_1.jpg"
    ) -> FileResponse:
        """The thin route reads the project and assigned-reviewer id through the
        presentation handlers; the access check stays at the route edge.
        """
        project = CarouselProject(
            topic="T", audience="A", niche="N", output_dir=str(tmp_path)
        )
        user = User(
            id=uuid4(),
            email="t@example.com",
            full_name="Test",
            role=UserRole.EDITOR,
            hashed_password="hash",
        )
        handlers = MagicMock()
        handlers.get_project = AsyncMock(return_value=project)
        handlers.get_assigned_reviewer_id = AsyncMock(return_value=None)
        with patch(
            "rag_backend.api.routes.carousels.preview.assert_carousel_project_access",
        ):
            return await preview_carousel_image(
                request=_mock_request(),
                project_id=project.id,
                filename=filename,
                user=user,
                handlers=handlers,
                lang="pt",
            )

    @staticmethod
    def _write(tmp_path: Path, *names: str) -> None:
        for name in names:
            file = tmp_path / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(name)

    # Scenario: HD image is served when available
    async def test_serves_hd_when_present(self, tmp_path: Path) -> None:
        self._write(
            tmp_path, "pt/hd/slide_1.jpg", "pt/slide_1.jpg", "images/slide_1.jpg"
        )
        response = await self._call_endpoint(tmp_path)
        assert response.path == str(tmp_path / "pt" / "hd" / "slide_1.jpg")

    # Scenario: Standard image is served when HD is missing
    async def test_falls_back_to_standard_when_hd_missing(self, tmp_path: Path) -> None:
        self._write(tmp_path, "pt/slide_1.jpg", "images/slide_1.jpg")
        response = await self._call_endpoint(tmp_path)
        assert response.path == str(tmp_path / "pt" / "slide_1.jpg")

    # Scenario: Hero image is served when both HD and standard are missing
    async def test_falls_back_to_hero_when_both_missing(self, tmp_path: Path) -> None:
        self._write(tmp_path, "images/slide_1.jpg")
        response = await self._call_endpoint(tmp_path)
        assert response.path == str(tmp_path / "images" / "slide_1.jpg")

    # Scenario: Returns 404 when no image exists in any tier
    # Scenario: Rejects path-traversal filename patterns
    @pytest.mark.parametrize("filename", ["slide_1.jpg", "../../../etc/passwd"])
    async def test_raises_404_when_no_image_found(
        self, tmp_path: Path, filename: str
    ) -> None:
        """Calling the handler directly bypasses FastAPI path validation."""
        with pytest.raises(HTTPException) as exc_info:
            await self._call_endpoint(tmp_path, filename)
        assert exc_info.value.status_code == 404

    # Scenario: Accepts safe filenames with hyphens, underscores, and dots
    async def test_accepts_safe_filename(self, tmp_path: Path) -> None:
        self._write(tmp_path, "pt/hd/slide_1-2.jpg")
        response = await self._call_endpoint(tmp_path, "slide_1-2.jpg")
        assert response.path == str(tmp_path / "pt" / "hd" / "slide_1-2.jpg")


class TestResolveBlogPreviewTitles:
    """Unit tests for _resolve_blog_preview_titles."""

    def _make_project(self, **kwargs: object) -> MagicMock:
        project = MagicMock()
        project.title = kwargs.get("title", "Default Title")
        project.title_en = kwargs.get("title_en")
        project.subtitle = kwargs.get("subtitle")
        project.subtitle_en = kwargs.get("subtitle_en")
        project.topic = kwargs.get("topic", "Default Topic")
        return project

    def test_en_with_translated_title(self) -> None:
        """Given English lang with translated title, when resolving, then translated title is used."""
        project = self._make_project(title="PT Title", title_en="EN Title")
        title, subtitle = _resolve_blog_preview_titles("en", "# Translated", project)
        assert title == "Translated"
        assert subtitle is None

    def test_en_with_title_en_fallback(self) -> None:
        """Given English lang with no translation, when resolving, then title_en is used."""
        project = self._make_project(title="PT Title", title_en="EN Title")
        title, subtitle = _resolve_blog_preview_titles("en", "Body", project)
        assert title == "EN Title"

    def test_en_with_title_fallback(self) -> None:
        """Given English lang with no title_en, when resolving, then title is used."""
        project = self._make_project(title="PT Title")
        title, subtitle = _resolve_blog_preview_titles("en", "Body", project)
        assert title == "PT Title"

    def test_en_with_topic_fallback(self) -> None:
        """Given English lang with no title, when resolving, then topic is used."""
        project = self._make_project(title=None, topic="Topic")
        title, subtitle = _resolve_blog_preview_titles("en", "Body", project)
        assert title == "Topic"

    def test_en_with_subtitle_en_fallback(self) -> None:
        """Given English lang with subtitle_en, when resolving, then subtitle_en is used."""
        project = self._make_project(subtitle_en="EN Subtitle")
        title, subtitle = _resolve_blog_preview_titles("en", "Body", project)
        assert subtitle == "EN Subtitle"

    def test_en_with_first_paragraph_fallback(self) -> None:
        """Given English lang with no subtitle_en, when resolving, then first paragraph is used."""
        project = self._make_project()
        title, subtitle = _resolve_blog_preview_titles("en", "First paragraph", project)
        assert subtitle == "First paragraph"

    def test_en_with_subtitle_fallback(self) -> None:
        """Given English lang with no first paragraph, when resolving, then subtitle is used."""
        project = self._make_project(subtitle="Subtitle")
        title, subtitle = _resolve_blog_preview_titles("en", "# Title", project)
        assert subtitle == "Subtitle"

    def test_pt_with_translated_title(self) -> None:
        """Given PT lang with translated title, when resolving, then translated title is used."""
        project = self._make_project(title="PT Title")
        title, subtitle = _resolve_blog_preview_titles("pt", "# Translated", project)
        assert title == "Translated"
        assert subtitle is None

    def test_pt_with_title_fallback(self) -> None:
        """Given PT lang with no translation, when resolving, then title is used."""
        project = self._make_project(title="PT Title")
        title, subtitle = _resolve_blog_preview_titles("pt", "Body", project)
        assert title == "PT Title"

    def test_pt_with_topic_fallback(self) -> None:
        """Given PT lang with no title, when resolving, then topic is used."""
        project = self._make_project(title=None, topic="Topic")
        title, subtitle = _resolve_blog_preview_titles("pt", "Body", project)
        assert title == "Topic"

    def test_pt_with_subtitle_fallback(self) -> None:
        """Given PT lang with no translated subtitle, when resolving, then subtitle is used."""
        project = self._make_project(subtitle="Subtitle")
        title, subtitle = _resolve_blog_preview_titles("pt", "# Title", project)
        assert subtitle == "Subtitle"


class TestSwipeTextForLanguage:
    """Unit tests for _swipe_text_for_language."""

    def test_returns_english_text_for_en(self) -> None:
        """Given English language code, when getting swipe text, then English text is returned."""
        result = _swipe_text_for_language(BLOG_LANGUAGE_EN)
        assert result == CAROUSEL_SWIPE_TEXT_EN

    def test_returns_portuguese_text_for_other(self) -> None:
        """Given non-English language code, when getting swipe text, then Portuguese text is returned."""
        result = _swipe_text_for_language("pt")
        assert result == CAROUSEL_SWIPE_TEXT_PT

    def test_returns_portuguese_text_for_es(self) -> None:
        """Given Spanish language code, when getting swipe text, then Portuguese text is returned."""
        result = _swipe_text_for_language("es")
        assert result == CAROUSEL_SWIPE_TEXT_PT
