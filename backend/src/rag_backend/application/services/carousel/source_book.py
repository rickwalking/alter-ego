"""The sources a carousel may name, and the true form of its source lines.

A company's slides cite by id and are checked by their own contract, so only the personal
pack is settled here.
"""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    prompts_of,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.constants.source_reference import SOURCE_KEY_CONTENT
from rag_backend.domain.source_lines import SourceBook
from rag_backend.domain.source_reference import (
    SourceReference,
    is_unread,
    references_of,
)


def source_book(
    given: EditorialWorkflowStartInput,
    mode: ContentModeBrief | None,
    notes: Sequence[str] = (),
) -> SourceBook | None:
    """What is known about the carousel's sources; None for a company's carousel.

    ``notes`` are what a person asked for, so a source they name is kept.
    """
    if prompts_of(mode).pack != PROMPT_PACK_LEGACY:
        return None
    read = [source for source in given.sources if not is_unread(source)]
    quotes = mode.quotes if mode else ()
    pages = [
        *references_of(read),
        *references_of([{"url": url} for url in (mode.news_sources if mode else ())]),
        *(
            SourceReference(address=quote.url, author=quote.name)
            for quote in quotes
            if quote.url
        ),
    ]
    texts = [source.get(SOURCE_KEY_CONTENT, "") for source in read]
    return SourceBook(
        references=tuple({page.address: page for page in reversed(pages)}.values()),
        given="\n".join([given.brief, *notes, *texts]),
    )


__all__ = ["source_book"]
