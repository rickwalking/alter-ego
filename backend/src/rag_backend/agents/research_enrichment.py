"""Deterministic web-research enrichment for the editorial workflow.

Runs BEFORE source synthesis so every workflow entry point (HTTP route, RAG chat
tool, DeepAgents subagent) researches the same way: user-provided URL sources are
navigated via the shared :class:`ResearchTool` and the topic is searched on
DuckDuckGo, with the hits appended as supplementary ``web_search`` sources.

This is intentionally NOT an agentic loop — ADR-0007 keeps workflow phases
deterministic. The same ``ResearchTool`` powers the chat-side ``researcher``
subagent; here it is driven by plain bounded code: capped scrape count,
bounded concurrency, SSRF guard, and graceful degradation on every failure path
(a dead link or a search outage must never fail a workflow start).

A source is navigable when it is explicitly source_type == "url" or its content is
nothing but an http(s) URL (_BARE_URL_RE, anchored), the same superset rule the legacy
route-edge scraping used.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from typing import Protocol

from rag_backend.agents.input_sanitizer import sanitize_web_content
from rag_backend.agents.research_page_details import with_page_details
from rag_backend.agents.research_relevance import (
    ResearchHit,
    hit_rejection,
    search_query_for,
)
from rag_backend.agents.tools.constants import (
    DEFAULT_SEARCH_SOURCE_TYPES,
    SOURCE_KEY_SNIPPET,
    SOURCE_KEY_TITLE,
    SOURCE_KEY_URL,
)
from rag_backend.agents.tools.url_safety import is_safe_research_target
from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_URL
from rag_backend.domain.constants.research_enrichment import (
    BLOCK_PAGE_MARKERS,
    BLOCK_PAGE_SCAN_CHARS,
    LOG_RESEARCH_HIT_FILTERED,
    MAX_CONCURRENT_SCRAPES,
    MAX_URL_SOURCES_SCRAPED,
    MAX_WEB_SEARCH_RESULTS,
    SOURCE_TYPE_WEB_SEARCH,
)
from rag_backend.domain.constants.url_safety import RESEARCH_TEXT_MAX_CHARS
from rag_backend.domain.protocols import ResearchEnrichmentParams, ResearchTool
from rag_backend.domain.run_work import (
    WORK_READING,
    WORK_SEARCHING,
    RunWork,
    site_of,
    tell_work,
)
from rag_backend.infrastructure.logging import get_logger

logger = get_logger()

_BARE_URL_RE = re.compile(r"^https?://\S+$")


class _PageReader(Protocol):
    """Whoever gives the text of a page."""

    async def scrape_url(self, url: str) -> str: ...


@dataclass(frozen=True)
class _ReadsMore:
    """The research tool, told to read more of each page than it does by itself."""

    tool: ResearchTool
    most: int

    async def scrape_url(self, url: str) -> str:
        return await self.tool.scrape_url(url, self.most)


def _reader(tool: ResearchTool, params: ResearchEnrichmentParams) -> _PageReader:
    usual = params.read_most == RESEARCH_TEXT_MAX_CHARS
    return tool if usual else _ReadsMore(tool, params.read_most)


async def enrich_sources(
    sources: list[dict[str, str]],
    params: ResearchEnrichmentParams,
) -> list[dict[str, str]]:
    """Navigate URL sources and append topic search hits, deterministically."""
    if params.research_tool is None:
        return sources
    enriched = await _scrape_url_sources(sources, _reader(params.research_tool, params))
    if params.topic:
        await tell_work(RunWork(WORK_SEARCHING))
        enriched.extend(
            await _search_topic_sources(params.research_tool, params.topic, params.most)
        )
    if not params.details:
        return enriched
    return await with_page_details(enriched, params.research_tool)


def _is_scrapeable(source: dict[str, str]) -> bool:
    content = source.get("content", "")
    if not content:
        return False
    if source.get("source_type") == SOURCE_TYPE_URL:
        return True
    return bool(_BARE_URL_RE.match(content))


async def _select_scrape_jobs(sources: list[dict[str, str]]) -> list[int]:
    """Pick the source indexes to navigate: safe URLs only, cap-bounded.

    The SSRF guard (scheme, internal names, and every DNS answer) runs at
    selection time so an unsafe URL never consumes a slot of the scrape budget
    (it is skipped with a warning instead). The scraper re-checks each
    redirect hop (QA r1 S-W1).
    """
    budget = MAX_URL_SOURCES_SCRAPED
    jobs: list[int] = []
    for index, source in enumerate(sources):
        if not _is_scrapeable(source):
            continue
        url = source.get("content", "")
        if not await is_safe_research_target(url):
            logger.warning("research_url_blocked", url=url)
            continue
        if budget == 0:
            logger.warning("research_url_cap_hit", url=url)
            continue
        budget -= 1
        jobs.append(index)
    return jobs


async def _scrape_url_sources(
    sources: list[dict[str, str]],
    research_tool: _PageReader,
) -> list[dict[str, str]]:
    """Replace navigable sources' content with scraped page text, bounded.

    The address that was the content is kept beside the text.
    """
    out = [dict(source) for source in sources]
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_SCRAPES)
    jobs = await _select_scrape_jobs(out)
    results = await asyncio.gather(
        *(_scrape_one(out[i]["content"], research_tool, semaphore) for i in jobs)
    )
    for index, scraped in zip(jobs, results, strict=True):
        out[index][SOURCE_KEY_URL] = out[index]["content"]
        if scraped is not None:
            out[index]["content"] = scraped
    return out


def _is_block_page(text: str) -> bool:
    """Detect anti-bot/CDN block pages so they never become research."""
    head = text[:BLOCK_PAGE_SCAN_CHARS].lower()
    return any(marker in head for marker in BLOCK_PAGE_MARKERS)


async def _scrape_one(
    url: str,
    research_tool: _PageReader,
    semaphore: asyncio.Semaphore,
) -> str | None:
    """Scrape one URL; ``None`` keeps the original content (graceful path)."""
    try:
        async with semaphore:
            await tell_work(RunWork(WORK_READING, site=site_of(url)))
            scraped = await research_tool.scrape_url(url)
    except Exception as exc:
        logger.warning("research_url_scrape_failed", url=url, error=str(exc))
        return None
    sanitized = sanitize_web_content(scraped)
    if _is_block_page(sanitized):
        logger.warning("research_url_block_page", url=url)
        return None
    return sanitized


async def _search_topic_sources(
    research_tool: ResearchTool,
    topic: str,
    most: int = MAX_WEB_SEARCH_RESULTS,
) -> list[dict[str, str]]:
    """Search the topic and shape the top relevant hits as ``web_search`` sources.

    bracketed tags are dropped from the query, and hits that are not
    Portuguese/English or share no keyword with the query are discarded.
    """
    query = search_query_for(topic)
    try:
        hits = await research_tool.search_web(query, list(DEFAULT_SEARCH_SOURCE_TYPES))
    except Exception as exc:
        logger.warning("research_search_failed", topic=topic, error=str(exc))
        return []
    found = [_relevant_source(hit, query) for hit in hits]
    sources = [source for source in found if source][:most]
    await tell_work(
        RunWork(WORK_SEARCHING, done=len(sources), dropped=len(hits) - len(sources))
    )
    return sources


def _relevant_source(hit: dict[str, str], query: str) -> dict[str, str] | None:
    """The hit as a ``web_search`` source, or None when empty or filtered."""
    snippet = hit.get(SOURCE_KEY_SNIPPET, "")
    if not snippet:
        return None
    title = hit.get(SOURCE_KEY_TITLE, "")
    url = hit.get(SOURCE_KEY_URL, "")
    reason = hit_rejection(ResearchHit(title=title, snippet=snippet), query)
    if reason is not None:
        logger.info(LOG_RESEARCH_HIT_FILTERED, url=url, reason=reason)
        return None
    return {
        "title": title,
        "content": sanitize_web_content(snippet),
        "source_type": SOURCE_TYPE_WEB_SEARCH,
        "url": url,
    }


__all__ = ["enrich_sources"]
