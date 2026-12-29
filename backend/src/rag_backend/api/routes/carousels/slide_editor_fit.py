"""Whether the edited texts fit and can be read where the final files draw them."""

from __future__ import annotations

import asyncio
from collections.abc import Collection, Sequence
from dataclasses import replace

from rag_backend.api.routes.carousels.slide_editor_support import OpenEditor
from rag_backend.modules.slide_editor.public import (
    CODE_TEXT_IN_THE_WAY,
    CODE_TEXT_TOO_LARGE,
    CODE_TEXT_UNREADABLE,
    SlideIssue,
    SlideWork,
    changed_slides,
    hidden_texts,
    look_with_added,
    overflowing,
)

_MSG_TOO_LARGE = "The text does not fit its place on the slide."
_TRIED = 3
"""How many texts are looked at for the one that is too long; each takes a browser."""

_HIDDEN = {
    CODE_TEXT_UNREADABLE: "A text is too close to the colour behind it.",
    CODE_TEXT_IN_THE_WAY: "A moved text leaves the slide or covers another text.",
}


async def unfit_texts(
    editor: OpenEditor, slides: Sequence[SlideWork], among: Collection[int]
) -> list[SlideIssue]:
    """The slides ``among`` these with a text that does not fit or cannot be read."""
    if not among:
        return []
    for language in editor.deck.languages:
        page = await asyncio.to_thread(editor.painter.final_page, slides, language)
        found = await overflowing(editor.deck, page) & frozenset(among)
        if found:
            return [
                SlideIssue(
                    *(CODE_TEXT_TOO_LARGE, _MSG_TOO_LARGE, index, language),
                    field=await _too_long(editor, slides, (index, language)),
                )
                for index in sorted(found)
            ]
        found = await unreadable_texts(editor, slides, (language, among))
        if found:
            return found
    return []


def _with_one_word(slide: SlideWork, language: str, path: str) -> SlideWork:
    """``slide`` with the text at ``path`` cut to its first word."""
    texts = dict(slide.texts[language])
    texts[path] = " ".join(texts[path].split()[:1])
    return replace(slide, texts={**slide.texts, language: texts})


async def _too_long(
    editor: OpenEditor, slides: Sequence[SlideWork], where: tuple[int, str]
) -> str | None:
    """The path of the text that, cut to one word, lets the slide ``where`` fit.

    Only a design family is asked: it sets all texts of a slide around each other, so
    what does not fit is not to be seen. The longest texts are tried, one at a time.
    """
    index, language = where
    if editor.deck.project.visual_template is None:
        return None
    works = {slide.index: slide for slide in slides}
    texts = works[index].texts[language]
    for path in sorted(texts, key=lambda each: -len(texts[each]))[:_TRIED]:
        shorter = {**works, index: _with_one_word(works[index], language, path)}
        page = await asyncio.to_thread(
            editor.painter.final_page, [*shorter.values()], language
        )
        if index not in await overflowing(editor.deck, page):
            return path
    return None


async def unreadable_texts(
    editor: OpenEditor,
    slides: Sequence[SlideWork],
    where: tuple[str, Collection[int]],
) -> list[SlideIssue]:
    """The slides of ``where``, a language and numbers, whose look hides a text.

    A slide whose colours and places nobody changed is as the template made it: not looked at.
    """
    language, among = where
    styled = {
        slide.index: look
        for slide in slides
        if slide.index in among
        and (look := look_with_added(slide)) is not None
        and (look.recolors or look.moves)
    }
    if not styled:
        return []
    page = await asyncio.to_thread(editor.painter.final_page, slides, language)
    found = await hidden_texts(editor.deck, page, styled)
    return [
        SlideIssue(code, _HIDDEN[code], index, language)
        for code, slides_found in found.items()
        for index in sorted(slides_found)
    ]


def worked_on(editor: OpenEditor, slides: Sequence[SlideWork]) -> frozenset[int]:
    """The slides with a changed text, size or look: the others are as made.

    A design family sets every text at the size that fits, so there a text as the
    pipeline wrote it can be too long as well: all of its slides are looked at.
    """
    if editor.deck.project.visual_template is not None:
        return frozenset(slide.index for slide in slides)
    sized = {s.index for s in slides if s.sizes or look_with_added(s) is not None}
    return changed_slides(editor.deck.current.slides, slides) | sized


__all__ = ["unfit_texts", "unreadable_texts", "worked_on"]
