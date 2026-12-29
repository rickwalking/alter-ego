"""Web research tool for carousel content generation."""

import asyncio

from rag_backend.application.services.tools.research_fetch import (
    fetch_public_document,
    strip_resource_hints,
)
from rag_backend.application.services.tools.research_route_guard import (
    block_all_requests,
)
from rag_backend.domain.constants.research_enrichment import (
    WEB_ADDRESS_PREFIXES,
    WEB_SEARCH_ENGINES,
)
from rag_backend.domain.constants.url_safety import (
    CHROMIUM_DISABLE_DNS_PREFETCH,
    MEDIA_TYPE_TEXT_PLAIN,
    RESEARCH_TEXT_MAX_CHARS,
    ROUTE_ALL_REQUESTS,
)
from rag_backend.domain.models import ResearchSourceType
from rag_backend.domain.page_details import PageDetails, ReadPage, read_page_details
from rag_backend.domain.protocols import ResearchTool


def _pages(query: str, engines: tuple[str, ...]) -> list[dict[str, str]]:
    """The pages the engines give, leaving out a row without a full web address."""
    from ddgs import DDGS

    with DDGS() as ddgs:
        raw = list(ddgs.text(query, max_results=10, backend=",".join(engines)))
    return [
        {
            "url": row["href"],
            "title": row.get("title", ""),
            "snippet": row.get("body", ""),
        }
        for row in raw
        if row.get("href", "").startswith(WEB_ADDRESS_PREFIXES)
    ]


def _first_answer(query: str) -> list[dict[str, str]]:
    """The pages of the first group of engines that has any.

    A group that fails does not stop the next one. When none has a page, the last
    failure is raised, so the caller can log why.
    """
    from ddgs.exceptions import DDGSException

    failure: DDGSException | None = None
    for engines in WEB_SEARCH_ENGINES:
        try:
            pages = _pages(query, engines)
        except DDGSException as exc:
            failure = exc
            continue
        if pages:
            return pages
    if failure is not None:
        raise failure
    return []


class PlaywrightResearchTool(ResearchTool):
    """Playwright-based web research implementation.

    ``wikimedia_agent`` is the name and contact given to Wikipedia and its sister sites.
    """

    def __init__(self, wikimedia_agent: str = "") -> None:
        self._wikimedia_agent = wikimedia_agent

    async def scrape_url(self, url: str) -> str:
        """The text of the page at ``url``; see ``read_page``."""
        return (await self.read_page(url)).text

    async def read_page(self, url: str) -> ReadPage:
        """The text of a page and what it says about itself, from one request.

        The document is fetched with redirects off and every hop checked
        before it is requested (QA r2 R2). Chromium only renders that HTML,
        with JavaScript off and every page request aborted, so it never
        reaches the network. Raises ``UnsafeResearchTargetError`` when the URL
        or any redirect hop is not allowed.

        Plain text is returned as is. Before rendering, resource hints are
        stripped and DNS prefetch is off, so the HTML cannot make Chromium
        resolve or connect to a host (QA r3 Q6).
        """
        from playwright.async_api import async_playwright

        document = await fetch_public_document(url, self._wikimedia_agent)
        if document.media_type == MEDIA_TYPE_TEXT_PLAIN:
            return ReadPage(text=document.html[:RESEARCH_TEXT_MAX_CHARS])
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True, args=[CHROMIUM_DISABLE_DNS_PREFETCH]
            )
            page = await browser.new_page(java_script_enabled=False)
            try:
                await page.route(ROUTE_ALL_REQUESTS, block_all_requests)
                await page.set_content(
                    strip_resource_hints(document.html),
                    wait_until="domcontentloaded",
                    timeout=15000,
                )
                content = await page.inner_text("body")
                return ReadPage(
                    text=content[:RESEARCH_TEXT_MAX_CHARS],
                    details=read_page_details(document.html),
                )
            finally:
                await browser.close()

    async def page_details(self, url: str) -> PageDetails:
        """Who published ``url``, who wrote it and when, as the page states.

        The same checked fetch as ``scrape_url``; nothing is rendered.
        """
        document = await fetch_public_document(url, self._wikimedia_agent)
        return read_page_details(document.html)

    @staticmethod
    async def search_web(
        query: str, _source_types: list[ResearchSourceType]
    ) -> list[dict[str, str]]:
        """Search the web via the `ddgs` library (DuckDuckGo + fallbacks).

        DuckDuckGo's HTML endpoint returns 403 to headless browsers from many
        server IPs, so we use the `ddgs` client library which handles UA
        rotation and returns clean results. The engine groups of
        ``WEB_SEARCH_ENGINES`` are asked one after the other until one has pages.

        Runs the sync library in a worker thread so it doesn't block the event loop.

        Returns list of dicts with 'url', 'title', 'snippet' keys.
        """
        return await asyncio.to_thread(_first_answer, query)
