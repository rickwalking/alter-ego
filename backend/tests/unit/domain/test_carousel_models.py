"""Unit tests for carousel domain models and design tokens."""

import pytest

from rag_backend.domain.models import (
    CarouselProject,
    CarouselTheme,
)


@pytest.mark.unit
class TestCarouselProjectBlogMethods:
    """Tests for CarouselProject blog i18n methods."""

    def test_get_blog_returns_pt_from_translations(self):
        """Should return Portuguese blog from translations."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )
        project.blog_markdown = "# PT Default\n\nConteudo."
        project.blog_translations = {
            "pt": "# PT\n\nConteudo em portugues.",
            "en": "# EN\n\nContent in English.",
        }

        result = project.get_blog("pt")
        assert result == "# PT\n\nConteudo em portugues."

    def test_get_blog_returns_en_from_translations(self):
        """Should return English blog from translations."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )
        project.blog_markdown = "# PT Default\n\nConteudo."
        project.blog_translations = {
            "pt": "# PT\n\nConteudo em portugues.",
            "en": "# EN\n\nContent in English.",
        }

        result = project.get_blog("en")
        assert result == "# EN\n\nContent in English."

    def test_get_blog_returns_default_when_no_translations(self):
        """Should return blog_markdown as fallback when no translations."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )
        project.blog_markdown = "# PT Default\n\nConteudo."

        result = project.get_blog("pt")
        assert result == "# PT Default\n\nConteudo."

    def test_get_blog_returns_none_when_no_content(self):
        """Should return None when no blog content exists."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )

        result = project.get_blog("pt")
        assert result is None

    def test_get_available_languages_with_translations(self):
        """Should return language keys from translations dict."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )
        project.blog_translations = {"pt": "content", "en": "content"}

        langs = project.get_available_languages()
        assert "pt" in langs
        assert "en" in langs

    def test_get_available_languages_with_default_only(self):
        """Should return pt when only blog_markdown exists."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )
        project.blog_markdown = "# Content"

        langs = project.get_available_languages()
        assert langs == ["pt"]

    def test_get_available_languages_with_no_content(self):
        """Should return empty list when no blog content."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )

        langs = project.get_available_languages()
        assert langs == []


@pytest.mark.unit
class TestCarouselProjectDesignMethods:
    """Tests for CarouselProject design token methods."""

    def test_get_design_returns_none_when_not_set(self):
        """Should return None when design tokens not set."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )

        assert project.get_design() is None

    def test_get_image_url_returns_api_url(self):
        """Should return API URL for carousel image."""

        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )
        project.output_dir = "/tmp/carousels/test"

        url = project.get_image_url("slide_1.jpg")
        assert url == f"/api/carousels/{project.id}/images/slide_1.jpg"

    def test_get_image_url_returns_none_when_no_output_dir(self):
        """Should return None when output_dir is not set."""
        project = CarouselProject(
            topic="Test",
            audience="Everyone",
            niche="Tech",
            theme=CarouselTheme.AI_COMPETITION,
        )

        assert project.get_image_url("slide_1.jpg") is None
