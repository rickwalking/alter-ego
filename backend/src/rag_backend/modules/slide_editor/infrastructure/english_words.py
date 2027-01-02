"""What a Portuguese subject is called in English, as Wikipedia links its articles.

Wikipedia learns the words and the address of this installation, like Commons.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import NotRequired

import httpx
from pydantic import TypeAdapter
from typing_extensions import TypedDict

from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords, main_words
from rag_backend.modules.slide_editor.infrastructure.photo_web import AGENT, PhotoWeb

WIKIPEDIA = "https://pt.wikipedia.org/w/api.php"
_NAME = "wikipedia"
_SECONDS = 3.0
_BRACKETS = re.compile(r"\s*\([^)]*\)|\s*,.*")
_SIGNS = re.compile(r"[|#<>\[\]{}]")
_MOST_WORDS = 6
_LIST = "disambiguation"
_MEANINGS = "20"
_ASKED = {
    "action": "query",
    "format": "json",
    "formatversion": "2",
    "prop": "langlinks|pageprops",
    "ppprop": _LIST,
    "lllang": "en",
    "lllimit": "50",
}


class _Link(TypedDict):
    title: str


class _Page(TypedDict):
    title: str
    langlinks: NotRequired[list[_Link]]
    pageprops: NotRequired[dict[str, str]]


_Move = TypedDict("_Move", {"from": str, "to": str})


class _Query(TypedDict, total=False):
    pages: list[_Page]
    normalized: list[_Move]
    redirects: list[_Move]


class _Answer(TypedDict, total=False):
    query: _Query


_ANSWER = TypeAdapter(_Answer)


def _first_up(words: str) -> str:
    return f"{words[:1].upper()}{words[1:]}"


class _Articles:
    """The articles that came, by the words they were asked for with."""

    def __init__(self, query: _Query) -> None:
        moves = [*query.get("normalized", []), *query.get("redirects", [])]
        self._moved = {each["from"]: each["to"] for each in moves}
        self._pages = {each["title"]: each for each in query.get("pages", [])}

    def _of(self, words: str) -> _Page | None:
        title = words
        for _ in range(2):
            title = self._moved.get(title, title)
        return self._pages.get(title)

    def english(self, words: str) -> str | None:
        """The English title, without what tells it from others of that name."""
        page = self._of(words)
        links = page.get("langlinks") if page else None
        return _BRACKETS.sub("", links[0]["title"]) if links else None

    def is_name(self, words: str) -> bool:
        """Whether the article writes a word after the first with a capital."""
        page = self._of(words)
        later = main_words(page["title"])[1:] if page else []
        return any(each[:1].isupper() for each in later)

    def is_subject(self, words: str) -> bool:
        """Whether an article is about it, not a list of what bears the name."""
        page = self._of(words)
        return page is not None and _LIST not in page.get("pageprops", {})

    def is_list(self, words: str) -> bool:
        """Whether its article only lists what bears the name."""
        page = self._of(words)
        return page is not None and _LIST in page.get("pageprops", {})

    def shared_english(self, start: str) -> str | None:
        """The English word that two articles whose titles begin so have in common."""
        titles = [each for each in self._pages if each.startswith(start)]
        words = Counter(each for title in titles if (each := self.english(title)))
        return next((word for word, times in words.most_common(1) if times > 1), None)


class EnglishWords:
    """Finds the English for what a person typed."""

    def __init__(self, contact: str) -> None:
        agent = f"{AGENT} ({contact})" if contact else AGENT
        headers = {"User-Agent": agent}
        self._web = PhotoWeb(_NAME, frozenset(), headers, _SECONDS)

    async def of(self, typed: str) -> PhotoWords:
        """The words with their English; without it when Wikipedia has none."""
        own = " ".join(_SIGNS.sub(" ", typed).split())
        each_word = [_first_up(each) for each in main_words(own)[:_MOST_WORDS]]
        whole = list(dict.fromkeys((_first_up(own), own.title())))
        titles = list(dict.fromkeys((*whole, *each_word)))
        articles = await self._articles({"redirects": "1", "titles": "|".join(titles)})
        for title in whole:
            if (english := articles.english(title)) is not None:
                return PhotoWords(
                    typed,
                    english,
                    is_name=articles.is_name(title),
                    is_certain=articles.is_subject(title),
                )
        if articles.is_list(whole[0]):
            return await self._shared(typed, whole[0])
        parts = [articles.english(each) for each in each_word]
        found = [part for part in parts if part is not None]
        if len(found) < len(each_word) or not found:
            return PhotoWords(typed)
        certain = all(map(articles.is_subject, each_word))
        return PhotoWords(typed, " ".join(found), is_certain=certain)

    async def _shared(self, typed: str, title: str) -> PhotoWords:
        """The English that the meanings of a word share: "Work" for "Trabalho"."""
        start = f"{title} ("
        articles = await self._articles({
            "generator": "prefixsearch",
            "gpssearch": start,
            "gpslimit": _MEANINGS,
        })
        english = articles.shared_english(start)
        return PhotoWords(typed, english, is_certain=english is not None)

    async def _articles(self, asked: dict[str, str]) -> _Articles:
        """The articles asked for; none when Wikipedia does not answer."""
        request = httpx.Request("GET", WIKIPEDIA, params=_ASKED | asked)
        try:
            answer = await self._web.ask(request, _ANSWER)
        except EditorRefusalError:
            answer = None
        return _Articles((answer or _Answer()).get("query", _Query()))


__all__ = ["WIKIPEDIA", "EnglishWords"]
