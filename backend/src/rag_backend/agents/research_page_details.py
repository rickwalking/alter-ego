"""Add who published a page, who wrote it and when to the sources that are pages.

A page that cannot be read, is refused by the address guard or takes too long keeps only
its address: the missing facts stay unknown.
"""

from __future__ import annotations

import asyncio

from rag_backend.agents.input_sanitizer import sanitize_web_content
from rag_backend.domain.constants.source_reference import (
    LOG_PAGE_DETAILS_FAILED,
    PAGE_DETAILS_AT_ONCE,
    PAGE_DETAILS_TIMEOUT_SECONDS,
    SOURCE_KEY_ADDRESS,
    SOURCE_KEY_AUTHOR,
    SOURCE_KEY_PUBLISHED,
    SOURCE_KEY_PUBLISHER,
)
from rag_backend.domain.page_details import PageDetails
from rag_backend.domain.protocols import PageDetailsTool, ResearchTool
from rag_backend.domain.source_reference import day_in_address
from rag_backend.infrastructure.logging import get_logger

logger = get_logger()


async def _read(
    url: str, tool: PageDetailsTool, slots: asyncio.Semaphore
) -> PageDetails:
    """What the page says of itself, or nothing."""
    try:
        async with slots, asyncio.timeout(PAGE_DETAILS_TIMEOUT_SECONDS):
            details = await tool.page_details(url)
    except Exception as exc:
        logger.warning(LOG_PAGE_DETAILS_FAILED, url=url, error=type(exc).__name__)
        return PageDetails()
    return details if isinstance(details, PageDetails) else PageDetails()


def described(source: dict[str, str], details: PageDetails) -> dict[str, str]:
    """The source with the facts its page states."""
    published = details.published or day_in_address(source[SOURCE_KEY_ADDRESS])
    facts = {
        SOURCE_KEY_PUBLISHER: sanitize_web_content(details.publisher),
        SOURCE_KEY_AUTHOR: sanitize_web_content(details.author),
        SOURCE_KEY_PUBLISHED: published,
    }
    return {**source, **{key: value for key, value in facts.items() if value}}


async def with_page_details(
    sources: list[dict[str, str]], tool: ResearchTool
) -> list[dict[str, str]]:
    """The sources, each page with the facts it states about itself."""
    if not isinstance(tool, PageDetailsTool):
        return sources
    slots = asyncio.Semaphore(PAGE_DETAILS_AT_ONCE)
    pages = [at for at, source in enumerate(sources) if source.get(SOURCE_KEY_ADDRESS)]
    found = await asyncio.gather(
        *(_read(sources[at][SOURCE_KEY_ADDRESS], tool, slots) for at in pages)
    )
    told = list(sources)
    for at, details in zip(pages, found, strict=True):
        told[at] = described(sources[at], details)
    return told


__all__ = ["described", "with_page_details"]
