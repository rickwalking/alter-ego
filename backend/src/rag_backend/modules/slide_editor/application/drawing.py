"""Draw a deck for the editor with the renderer and rules of the final files."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from html import unescape
from pathlib import Path, PurePosixPath

from rag_backend.application.services.carousel.carousel_export_assets import (
    avatar_source,
)
from rag_backend.application.services.carousel.image_artwork import COVER_SLIDE
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.nodes.export import rewrite_asset_paths
from rag_backend.application.services.carousel.theme_resolver import resolve_theme
from rag_backend.application.services.carousel.types import (
    SlideData,
    slides_data_for_language,
)
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.css.export_canvas import (
    EXPORT_CANVAS_CSS,
    EXPORT_PAGE_HEIGHT,
    EXPORT_PAGE_WIDTH,
)
from rag_backend.application.services.carousel_template.css.export_pov import (
    pov_export_css,
)
from rag_backend.application.services.carousel_template.etiqueta.photo import (
    PICTURE_ATTRIBUTE,
    PICTURE_MISSING,
)
from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    HAND_FACE,
    HEADING_FACE,
    font_data_uri,
    font_file,
)
from rag_backend.application.services.carousel_template.families.registry import (
    drawn_colors,
    family_of,
)
from rag_backend.application.services.carousel_template.look_css import NO_PICTURE
from rag_backend.application.services.carousel_template.strategies.photo_errors import (
    HookPhotoError,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
)
from rag_backend.application.services.pictures.version import with_version
from rag_backend.domain.constants import (
    LANGUAGE_EN,
    LANGUAGE_PT,
    SHARED_IMAGES_DIR_NAME,
)
from rag_backend.domain.constants.creator_asset import ARTIFACT_ASSETS_DIR
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.labels import (
    is_label,
)
from rag_backend.modules.slide_editor.constants import CODE_PHOTO_MISSING
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideWork,
)

FONTS_DIR = "fonts"
_ETIQUETA_FONTS = (HEADING_FACE.filename, HAND_FACE.filename)
_NEON_SLIDE, _ETIQUETA_SLIDE = ".ig-slide-inner", "[data-etiqueta-slide]"
_COLOR = re.compile(r"#[0-9a-f]{6}$")
_HEAD_END = "</head>"
_PICTURE_SOURCE = re.compile(r'(<img\b[^>]*?\bsrc=")([^"]+)(")')
_DRAWN_INSTEAD = re.compile(
    rf'data-etiqueta-slide="(\d+)"[^>]* {PICTURE_ATTRIBUTE}="{PICTURE_MISSING}"'
)
_SLIDE_PICTURE = re.compile(rf"{SHARED_IMAGES_DIR_NAME}/slide_(\d+)\.jpg$")


@dataclass(frozen=True)
class Drawing:
    """A page with every slide, and how to find a slide in it.

    ``without_picture`` names the slides whose picture is not made, and
    ``without_own_picture`` those with no picture to go back to when somebody takes the
    chosen one off: none is made for a cover a company chose. ``backgrounds``
    tells whether a slide can get another background, shade, label and letter weight: a
    template that draws its own objects and measures its type has its own. ``palette``
    are the colours the template uses, to choose from.
    """

    page: str
    slide_selector: str
    page_width: int = EXPORT_PAGE_WIDTH
    page_height: int = EXPORT_PAGE_HEIGHT
    without_picture: tuple[int, ...] = ()
    without_own_picture: tuple[int, ...] = ()
    backgrounds: bool = True
    palette: tuple[str, ...] = ()


@dataclass(frozen=True)
class Painter:
    """Draws the deck of one carousel."""

    deck: EditorDeck
    layouts: SlideLayoutRegistry

    def final_page(self, slides: Sequence[SlideWork], language: str) -> str:
        """The page the exporter would open."""
        return self._page(self.deck.slide_data(slides), language, editing=False)

    def drawing(
        self, slides: Sequence[SlideWork], language: str, files_url: str
    ) -> Drawing:
        """The same page with its texts marked, its files under ``files_url``.

        The page's fonts are files too: a page of the site loads no font written inside
        a stylesheet.
        """
        drawn = self._drawn(slides, language, files_url)
        numbers = (slide.index for slide in slides)
        return replace(
            drawn, without_own_picture=tuple(filter(self._has_no_own, numbers))
        )

    def _has_no_own(self, slide: int) -> bool:
        """Whether nothing is under the picture chosen for the slide.

        The first slide of other carousels has a photo or a cover from elsewhere.
        """
        project = self.deck.project
        chosen = carousel_profile(project).visual.cover is not None
        if slide == COVER_SLIDE and (not chosen or project.slide_cover is not None):
            return False
        name = f"{SHARED_IMAGES_DIR_NAME}/slide_{slide}.jpg"
        return drawing_file(project, name) is None

    def _drawn(
        self, slides: Sequence[SlideWork], language: str, files_url: str
    ) -> Drawing:
        works = {slide.index: slide for slide in slides}
        marked = [
            replace(data, text_sizes=_all_texts(works[data.slide_number]))
            for data in self.deck.slide_data(slides)
        ]
        page = rewrite_asset_paths(
            self._page(marked, language, editing=True), files_url
        )
        page, missing = self._without_missing(page, files_url)
        if family_of(self.deck.project) is not None:
            return Drawing(
                page, _NEON_SLIDE, without_picture=missing, palette=self._palette()
            )
        if self._is_etiqueta():
            for font in _ETIQUETA_FONTS:
                address = with_version(
                    f"{files_url}{FONTS_DIR}/{font}", font_file(font)
                )
                page = page.replace(font_data_uri(font), address)
            return Drawing(
                page,
                _ETIQUETA_SLIDE,
                without_picture=tuple(map(int, _DRAWN_INSTEAD.findall(page))),
                backgrounds=False,
                palette=self._palette(),
            )
        rules = f"<style>{EXPORT_CANVAS_CSS}{pov_export_css(hd=False)}</style>"
        return Drawing(
            page.replace(_HEAD_END, f"{rules}\n{_HEAD_END}", 1),
            _NEON_SLIDE,
            without_picture=missing,
            palette=self._palette(),
        )

    def _palette(self) -> tuple[str, ...]:
        """The template's own colours, each once."""
        family = family_of(self.deck.project)
        if family is not None:
            return drawn_colors(family, self.deck.project)
        if self._is_etiqueta():
            colors = carousel_profile(self.deck.project).visual.palette
        else:
            colors = resolve_theme(self.deck.project)
        found = (value.lower() for value in colors.values())
        return tuple(dict.fromkeys(each for each in found if _COLOR.match(each)))

    def _without_missing(
        self, page: str, files_url: str
    ) -> tuple[str, tuple[int, ...]]:
        """A picture that is not made leaves its place empty, not a broken sign.

        One that is there is named with its version, so that a page that is open shows
        the new one after it is drawn again.

        Returns the page, and the slides left without their picture.
        """
        missing: set[int] = set()

        def _shown(found: re.Match[str]) -> str:
            source = found[2]
            name = unescape(source).removeprefix(files_url)
            if name == source:
                return found[0]
            picture = _SLIDE_PICTURE.search(name)
            if file := drawing_file(self.deck.project, name):
                return f"{found[1]}{with_version(source, file)}{found[3]}"
            if picture:
                missing.add(int(picture[1]))
            return f"{found[1]}{NO_PICTURE}{found[3]}"

        drawn = _PICTURE_SOURCE.sub(_shown, page)
        return drawn, tuple(sorted(missing))

    def _is_etiqueta(self) -> bool:
        profile = carousel_profile(self.deck.project)
        return profile.visual.template == TEMPLATE_ETIQUETA

    def _page(self, data: list[SlideData], language: str, *, editing: bool) -> str:
        """Portuguese is drawn without a language, as the final files are."""
        allowed = self.deck.policy.intentional_lowercase_allowlist
        try:
            return run_design(
                self.deck.project,
                slides_data_for_language(data, language, allowed),
                template=CarouselTemplateBuilder(),
                language=LANGUAGE_EN if language == LANGUAGE_EN else None,
                strategy_registry=self.layouts,
                editing=editing,
            )
        except HookPhotoError as exc:
            raise EditorRefusalError(CODE_PHOTO_MISSING, 1) from exc


def _all_texts(slide: SlideWork) -> dict[str, dict[str, int]]:
    """A step for every text of the slide, so each one is marked; a label has none."""
    return {
        language: {
            path: slide.sizes.get(language, {}).get(path, 0)
            for path in slide.texts.get(language, {})
            if not is_label(path)
        }
        for language in (LANGUAGE_PT, LANGUAGE_EN)
    }


def drawing_file(project: CarouselProject, name: str) -> Path | None:
    """The file a drawing refers to as ``name``; None for anything else.

    The avatar is copied next to the slides only when they are exported, so before that
    it comes from where it is shipped.
    """
    parts = PurePosixPath(name).parts
    if parts in {(FONTS_DIR, font) for font in _ETIQUETA_FONTS}:
        return font_file(parts[1])
    if parts[:1] not in {(SHARED_IMAGES_DIR_NAME,), (ARTIFACT_ASSETS_DIR,)}:
        return None
    if project.output_dir:
        root = (Path(project.output_dir) / parts[0]).resolve()
        found = root.joinpath(*parts[1:]).resolve()
        if found.is_relative_to(root) and found.is_file():
            return found
    avatar = carousel_profile(project).identity.avatar_asset
    if avatar is not None and parts == (SHARED_IMAGES_DIR_NAME, avatar):
        return avatar_source(avatar)
    return None


__all__ = ["Drawing", "Painter", "drawing_file"]
