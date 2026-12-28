"""What a person keeps while editing slides: texts, sizes, looks and approvals."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import TypeAlias

from rag_backend.domain.models.slide_look import LOOK_KEY, clean_look
from rag_backend.domain.text_sizes import TEXT_SIZES_KEY, clean_text_sizes
from rag_backend.modules.slide_editor.constants import CODE_SLIDES_HELD, VersionKind

LANGUAGES = ("pt", "en")
_INDEX, _TEXTS, _APPROVED, _LISTS = "index", "texts", "approved", "lists"

Lists: TypeAlias = Mapping[str, tuple[str, ...]]
"""The icon of each point of a slide, by the name of the list."""


@dataclass(frozen=True)
class SlideWork:
    """One slide: its texts and size steps by language and path, look and approval.

    An empty ``look`` is the template's own. None, in what a page sends, says nothing
    about it. The same goes for ``lists``, the points of the slide.
    """

    index: int
    texts: Mapping[str, Mapping[str, str]]
    sizes: Mapping[str, Mapping[str, int]] = field(default_factory=dict)
    approved: bool = False
    look: Mapping[str, object] | None = None
    lists: Lists | None = None

    def same_content(self, other: SlideWork) -> bool:
        """Whether both would be drawn alike, approved or not."""
        return (
            self.texts == other.texts
            and self.sizes == other.sizes
            and (self.look or {}) == (other.look or {})
            and (self.lists or {}) == (other.lists or {})
        )

    def as_json(self) -> dict[str, object]:
        """The slide as it is stored."""
        look = {LOOK_KEY: dict(self.look)} if self.look else {}
        lists = {name: list(icons) for name, icons in (self.lists or {}).items()}
        return {
            _INDEX: self.index,
            _TEXTS: {language: dict(each) for language, each in self.texts.items()},
            TEXT_SIZES_KEY: {name: dict(each) for name, each in self.sizes.items()},
            _APPROVED: self.approved,
            **look,
            **({_LISTS: lists} if self.lists is not None else {}),
        }


def _texts(raw: object) -> dict[str, dict[str, str]]:
    given = raw if isinstance(raw, Mapping) else {}
    return {
        language: {str(path): str(text) for path, text in each.items()}
        for language in LANGUAGES
        if isinstance(each := given.get(language), Mapping)
    }


def _lists(raw: object) -> Lists | None:
    """The stored lists; None in work kept before slides had them."""
    if not isinstance(raw, Mapping):
        return None
    return {
        str(name): tuple(str(icon) for icon in icons)
        for name, icons in raw.items()
        if isinstance(icons, list)
    }


def slides_from_json(raw: object) -> tuple[SlideWork, ...]:
    """The stored slides; what is not a slide is left out."""
    items = raw if isinstance(raw, list) else []
    return tuple(
        SlideWork(
            index=int(item[_INDEX]),
            texts=_texts(item.get(_TEXTS)),
            sizes=clean_text_sizes(item.get(TEXT_SIZES_KEY)) or {},
            approved=item.get(_APPROVED) is True,
            look=clean_look(item.get(LOOK_KEY)),
            lists=_lists(item.get(_LISTS)),
        )
        for item in items
        if isinstance(item, Mapping) and isinstance(item.get(_INDEX), int)
    )


@dataclass(frozen=True)
class DraftToken:
    """The state of the draft a person last saw.

    ``revision`` grows with every save. ``based_on`` names the carousel's own slides
    the draft started from, so a slide rewritten elsewhere is noticed too.
    """

    revision: int
    based_on: str


@dataclass(frozen=True)
class StoredDraft:
    """The saved draft; no slides after the carousel was finished."""

    token: DraftToken
    slides: tuple[SlideWork, ...] | None
    saved_at: datetime | None = None
    saved_by: str | None = None


@dataclass(frozen=True)
class DraftVersion:
    """One kept version of the slides."""

    number: int
    kind: VersionKind
    based_on: str
    slides: tuple[SlideWork, ...]
    started_at: datetime
    saved_at: datetime
    saved_by: str | None = None
    saved_by_name: str | None = None


@dataclass(frozen=True)
class SlideIssue:
    """Something the checks found, with the text it is about when they know it."""

    code: str
    message: str
    slide_index: int | None
    locale: str | None = None
    field: str | None = None
    blocking: bool = True


class EditorRefusalError(Exception):
    """The request cannot be done; ``code`` says why."""

    def __init__(self, code: str, slide_index: int | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.slide_index = slide_index


class SlidesHeldError(EditorRefusalError):
    """The checks hold a slide that was to be approved or finished."""

    def __init__(self, issues: Sequence[SlideIssue]) -> None:
        super().__init__(CODE_SLIDES_HELD)
        self.issues = tuple(issues)


class DraftChangedError(Exception):
    """Someone saved first, or the carousel's own slides changed."""


__all__ = [
    "LANGUAGES",
    "DraftChangedError",
    "DraftToken",
    "DraftVersion",
    "EditorRefusalError",
    "Lists",
    "SlideIssue",
    "SlideWork",
    "SlidesHeldError",
    "StoredDraft",
    "slides_from_json",
]
