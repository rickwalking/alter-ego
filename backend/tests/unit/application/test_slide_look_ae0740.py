"""The look a person gives a slide, as it is kept and drawn.

Gherkin: tests/features/slide_look_ae0740.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import pytest

from rag_backend.application.services.carousel.artifact_build_types import (
    _hashed_extras,
)
from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    merge_localized_slide_edits,
)
from rag_backend.application.services.carousel_template.look_css import (
    look_style,
    styled_markup,
)
from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.application.services.carousel_template.word_runs import (
    WordMarks,
    mark_words,
)
from rag_backend.domain.models.slide_look import (
    SlideLook,
    WordStyle,
    clean_look,
    look_of,
)
from rag_backend.infrastructure.external.playwright_artwork_check import (
    missing_artwork_violations,
)
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from rag_backend.modules.slide_editor.domain.models import SlideWork
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

Json = dict[str, object]
THEME = {"primary": "#8b5cf6", "accent": "#f59e0b", "background": "#0a0e17"}
RED = "#e11d2e"
NEEDED = 4.5
SHADED: Json = {"shade": {"strength": 40}}
_INK = re.compile(r"--text: (#[0-9a-f]{6});")


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None = None) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), {}))


def _styled(deck: EditorDeck, look: Json) -> list[SlideWork]:
    slides = list(deck.current.slides)
    slides[2] = replace(slides[2], look=clean_look(look))
    return slides


def _page(deck: EditorDeck, slides: list[SlideWork], language: str = "pt") -> str:
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


def _look(**parts: object) -> SlideLook:
    return SlideLook.model_validate(parts)


class TestKept:
    @pytest.mark.parametrize(
        "raw",
        [
            None,
            {},
            "red",
            {"version": 1},
            {"version": 2, "shade": {"strength": 40}},
            {"backdrop": {"color": "red;}"}},
            {"backdrop": {"zoom": 900}},
            {"shade": {"angle": 360}},
            {"texts": {"pt": {"heading": {"weight": 350}}}},
            {"texts": {"pt": {"a b": {"weight": 300}}}},
            {"texts": {"fr": {"heading": {"weight": 300}}}},
            {"texts": {"pt": {"heading": {}}}, "words": {"en": {"body": []}}},
            {"label": {"pt": "x" * 29}},
            {"picture": "https://elsewhere.test/a.jpg"},
        ],
    )
    def test_what_changes_nothing_or_cannot_be_read_is_no_look(
        self, raw: object
    ) -> None:
        # Scenario: A look that cannot be drawn
        assert clean_look(raw) is None
        assert look_of(raw) is None

    def test_only_what_was_set_is_kept(self) -> None:
        kept = clean_look({
            "shade": {"strength": 40},
            "texts": {"pt": {"heading": {"italic": False}, "body": {}}, "en": {}},
        })
        assert kept is not None
        assert kept.keys() == {"version", "shade", "texts"}
        assert kept["texts"] == {"pt": {"heading": {"italic": False}}}
        assert clean_look(kept) == kept

    @pytest.mark.parametrize(
        ("parts", "expected"),
        [
            ({"texts": {"pt": {"heading": {"weight": 300}}}}, False),
            ({"texts": {"pt": {"heading": {"color": RED}}}}, True),
            ({"words": {"en": {"body": [{"words": "um", "color": RED}]}}}, True),
            ({"words": {"en": {"body": [{"words": "um", "bold": True}]}}}, False),
            ({"label": {"pt": "Novo"}}, True),
            ({"shade": {}}, True),
            ({"backdrop": {"zoom": 120}}, True),
        ],
    )
    def test_a_look_knows_if_it_changes_colours(
        self, parts: Json, *, expected: bool
    ) -> None:
        assert _look(**parts).recolors is expected


class TestStored:
    def test_the_look_goes_with_the_slide_and_leaves_it_again(self) -> None:
        # Scenario: The look reaches the final files
        deck = _deck()
        row = deck.source.rows[2]
        record = deck.records_of(_styled(deck, SHADED))[2]
        written = slide_with_copy(row, record)
        kept = clean_look(SHADED)
        assert (written.extras or {})["look"] == kept
        assert _hashed_extras(written)["look"] == kept
        assert "look" not in _hashed_extras(row)
        projected = localized_from_slides([written])[0]
        assert projected["look"] == kept
        original = slide_with_copy(written, {**projected, "look": {}})
        assert "look" not in (original.extras or {})

    def test_an_edit_without_a_look_leaves_the_saved_one(self) -> None:
        # Scenario: A look that is not sent stays
        kept = clean_look(SHADED)
        saved = [{"slide_index": 1, "look": kept}]
        for edit, expected in (
            ({"slide_index": 1}, kept),
            ({"slide_index": 1, "look": {}}, {}),
        ):
            (merged,) = merge_localized_slide_edits(saved, [edit])
            assert merged["look"] == expected


class TestDrawn:
    # Scenario: A slide nobody styled
    @pytest.mark.parametrize("company", [None, TEST_COMPANY])
    def test_a_deck_nobody_styled_is_drawn_as_before(self, company: str | None) -> None:
        deck = _deck(company)
        page = _page(deck, list(deck.current.slides))
        for sign in ("data-look", "slide-text", "slide-word", "look-label"):
            assert sign not in page
        assert look_style(3, None, THEME) == ""
        assert styled_markup("<b>x</b>", None, "pt") == "<b>x</b>"

    def test_only_the_styled_slide_and_language_change(self) -> None:
        # Scenario: A look is kept and drawn
        deck = _deck()
        look = {
            "label": {"pt": "Novo <hoje>"},
            "texts": {"pt": {"heading": {"italic": True, "align": "center"}}},
        }
        page = _page(deck, _styled(deck, look))
        assert re.findall(r'inner" data-look="(\d+)"', page) == ["3"]
        assert page.count('class="look-label"') == 1
        assert "Novo &lt;hoje&gt;" in page
        assert "font-style:italic;text-align:center" in page
        english = _page(deck, _styled(deck, look), "en")
        assert 'class="look-label"' not in english
        assert "font-style:italic" not in english

    def test_a_template_that_measures_its_type_keeps_weight_and_background(
        self,
    ) -> None:
        deck = _deck(TEST_COMPANY)
        look = {
            "backdrop": {"source": "flat", "color": RED},
            "texts": {"pt": {"heading": {"weight": 200, "color": RED}}},
        }
        page = _page(deck, _styled(deck, look))
        assert "data-look" not in page
        assert "font-weight:200" not in page
        assert f"color:{RED}" in page

    def test_a_filter_changes_the_picture_only(self) -> None:
        # Scenario: A look is kept and drawn
        look = _look(
            backdrop={"saturation": 0, "blur": 4, "focus_x": 10, "zoom": 150},
            shade={"color": RED, "strength": 50, "start": 80, "end": 20},
        )
        css = look_style(3, look, THEME)
        assert "saturate(0%) blur(calc(4 * var(--px)))" in css
        assert "object-position: 10% 25%" in css
        assert "scale(1.524)" in css
        assert "rgba(225,29,46,0) 20%, rgba(225,29,46,0.5) 80%" in css
        assert "visibility: hidden" not in css
        assert "--text:" not in css
        untouched = look_style(3, _look(backdrop={}), THEME)
        assert "filter" not in untouched
        assert "object-position" not in untouched
        assert "radial" in look_style(3, _look(backdrop={"effect": "dots"}), THEME)

    # Scenario: A background of colour
    @pytest.mark.parametrize(
        "colors",
        [("#ffffff", None), ("#0b0d10", None), ("#ffe14d", "#f7b0c8"), (RED, None)],
    )
    def test_texts_take_a_colour_that_can_be_read(
        self, colors: tuple[str, str | None]
    ) -> None:
        first, second = colors
        backdrop = {"source": "gradient" if second else "flat", "color": first}
        if second:
            backdrop["color_to"] = second
        css = look_style(3, _look(backdrop=backdrop), THEME)
        found = _INK.search(css)
        assert found is not None
        for color in filter(None, colors):
            assert contrast_of(found[1], color) >= NEEDED
        assert "visibility: hidden" in css
        assert ("linear-gradient" in css) is (second is not None)


# Scenario: A colour in the place of a picture that was not made
@pytest.mark.parametrize("source", ["flat", "gradient"])
def test_a_slide_of_colour_needs_no_picture(source: str, tmp_path: Path) -> None:
    deck = _deck()
    page = _page(deck, _styled(deck, {"backdrop": {"source": source}}))
    named = {each.slide_number for each in missing_artwork_violations(page, tmp_path)}
    assert named
    assert 3 not in named
    filtered = _page(deck, _styled(deck, {"backdrop": {"saturation": 0}}))
    everywhere = missing_artwork_violations(filtered, tmp_path)
    assert {each.slide_number for each in everywhere} == named | {3}


class TestWords:
    MARKS = WordMarks("[", "]", lambda css: f"{css}|")

    def _marked(self, text: str, *styles: Json) -> str:
        found = [WordStyle.model_validate(style) for style in styles]
        return mark_words(text, found, self.MARKS)

    # Scenario: Words with a style of their own
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("um dois três", "um [color:#e11d2e|dois três]"),
            (
                "um **dois** três",
                "um **[color:#e11d2e|dois]**[color:#e11d2e| três]",
            ),
            (
                "um <strong>dois</strong> três",
                "um <strong>[color:#e11d2e|dois]</strong>[color:#e11d2e| três]",
            ),
            ("um `dois` três", "um `[color:#e11d2e|dois]`[color:#e11d2e| três]"),
        ],
    )
    def test_marks_close_before_emphasis(self, text: str, expected: str) -> None:
        assert self._marked(text, {"words": "dois três", "color": RED}) == expected

    def test_the_second_of_two_equal_words(self) -> None:
        style = {"words": "sim", "nth": 2, "italic": True}
        assert self._marked("sim, sim", style) == "sim, [font-style:italic|sim]"

    def test_a_later_style_wins(self) -> None:
        marked = self._marked(
            "um dois",
            {"words": "um dois", "bold": True},
            {"words": "dois", "bold": False},
        )
        assert marked == "[font-weight:800|um ][font-weight:400|dois]"

    def test_words_that_are_gone_have_no_style(self) -> None:
        # Scenario: Styled words that are gone
        for style in ({"words": "três"}, {"words": "um", "nth": 2}):
            assert self._marked("um dois", {**style, "color": RED}) == "um dois"
