"""Whether the edited texts fit where the final files draw them."""

from __future__ import annotations

import asyncio
from collections.abc import Collection, Sequence

from rag_backend.api.routes.carousels.slide_editor_support import OpenEditor
from rag_backend.modules.slide_editor.public import (
    CODE_TEXT_TOO_LARGE,
    SlideIssue,
    SlideWork,
    changed_slides,
    overflowing,
)

_MSG_TOO_LARGE = "The text does not fit its place on the slide."


async def unfit_texts(
    editor: OpenEditor, slides: Sequence[SlideWork], among: Collection[int]
) -> list[SlideIssue]:
    """The slides ``among`` these whose text the export would refuse."""
    if not among:
        return []
    for language in editor.deck.languages:
        page = await asyncio.to_thread(editor.painter.final_page, slides, language)
        found = await overflowing(editor.deck, page) & frozenset(among)
        if found:
            return [
                SlideIssue(CODE_TEXT_TOO_LARGE, _MSG_TOO_LARGE, index, language)
                for index in sorted(found)
            ]
    return []


def worked_on(editor: OpenEditor, slides: Sequence[SlideWork]) -> frozenset[int]:
    """The slides with a changed text or a chosen size: the others are as made."""
    sized = {slide.index for slide in slides if slide.sizes}
    return changed_slides(editor.deck.current.slides, slides) | sized


__all__ = ["unfit_texts", "worked_on"]
