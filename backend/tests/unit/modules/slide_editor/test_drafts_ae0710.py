"""The draft of a carousel's slides and its versions.

Gherkin: tests/features/slide_editor_ae0710.feature
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from rag_backend.modules.slide_editor.application.drafts import (
    CurrentSlides,
    DraftWrite,
    SlideDrafts,
    VersionWrite,
)
from rag_backend.modules.slide_editor.constants import (
    MAX_VERSIONS,
    SAME_VERSION_WINDOW,
    VersionKind,
)
from rag_backend.modules.slide_editor.domain.models import (
    DraftChangedError,
    DraftToken,
    DraftVersion,
    SlideWork,
    StoredDraft,
    slides_from_json,
)

pytestmark = pytest.mark.unit
_START = datetime(2026, 1, 1, tzinfo=UTC)


class _Rows:
    """The rows of one carousel, in memory."""

    def __init__(self) -> None:
        self.draft: StoredDraft | None = None
        self.kept: dict[int, DraftVersion] = {}
        self.time = _START

    def now(self) -> datetime:
        return self.time

    async def read(self) -> StoredDraft | None:
        return self.draft

    async def write(self, expected: int, draft: DraftWrite) -> bool:
        if (self.draft.token.revision if self.draft else 0) != expected:
            return False
        token = DraftToken(expected + 1, draft.based_on)
        self.draft = StoredDraft(token, draft.slides, self.time, draft.user_id)
        return True

    async def newest(self) -> DraftVersion | None:
        return self.kept[max(self.kept)] if self.kept else None

    async def versions(self) -> list[DraftVersion]:
        return [self.kept[number] for number in sorted(self.kept, reverse=True)]

    async def keep(self, version: VersionWrite) -> None:
        self.kept[version.number] = DraftVersion(
            version.number,
            version.kind,
            version.draft.based_on,
            version.draft.slides or (),
            version.started_at,
            self.time,
            version.draft.user_id,
        )

    async def drop_older_than(self, number: int) -> None:
        self.kept = {n: each for n, each in self.kept.items() if n >= number}

    def kinds(self) -> list[tuple[int, str]]:
        return [(number, each.kind.value) for number, each in self.kept.items()]


def _slides(heading: str) -> tuple[SlideWork, ...]:
    return (SlideWork(1, {"pt": {"heading": heading}}),)


def _drafts(rows: _Rows, based_on: str = "own") -> SlideDrafts:
    return SlideDrafts(rows, CurrentSlides(_slides("own"), based_on), rows.now)


# Scenario: Someone else saved first
async def test_only_the_draft_last_seen_can_be_saved() -> None:
    rows = _Rows()
    drafts = _drafts(rows)
    seen = (await drafts.open()).token
    saved = await drafts.save(seen, _slides("mine"), "ana")
    assert (saved.token.revision, (await drafts.open()).slides) == (1, _slides("mine"))
    with pytest.raises(DraftChangedError):
        await drafts.save(seen, _slides("theirs"), "bia")
    with pytest.raises(DraftChangedError):
        await drafts.finish(seen, _slides("theirs"), "bia")
    assert (await drafts.open()).slides == _slides("mine")


# Scenario: The carousel's own slides changed
async def test_a_draft_of_other_slides_is_not_offered() -> None:
    rows = _Rows()
    seen = (await _drafts(rows).open()).token
    saved = await _drafts(rows).save(seen, _slides("mine"), "ana")
    rewritten = _drafts(rows, "rewritten")
    opened = await rewritten.open()
    assert (opened.slides, opened.saved_at) == (_slides("own"), None)
    assert opened.token == DraftToken(1, "rewritten")
    with pytest.raises(DraftChangedError):
        await rewritten.save(saved.token, _slides("mine"), "ana")
    await rewritten.save(opened.token, _slides("again"), "ana")
    assert rows.kinds() == [(1, "start"), (2, "edit"), (3, "start"), (4, "edit")]
    assert rows.kept[2].slides == _slides("mine")


async def _save(rows: _Rows, text: str, user: str = "ana") -> None:
    drafts = _drafts(rows)
    await drafts.save((await drafts.open()).token, _slides(text), user)


# Scenario: An earlier version is put back
async def test_one_version_for_a_few_minutes_of_one_person() -> None:
    rows = _Rows()
    for minutes in (0, 2, 2):
        rows.time += timedelta(minutes=minutes)
        await _save(rows, f"after {minutes}")
    assert rows.kinds() == [(1, "start"), (2, "edit")]
    rows.time += timedelta(minutes=2)
    await _save(rows, "a new stretch, not a sliding one")
    await _save(rows, "someone else", "bia")
    assert [number for number, _kind in rows.kinds()] == [1, 2, 3, 4]
    assert rows.kept[1].slides == _slides("own")


# Scenario: Only so many versions are kept
async def test_the_oldest_versions_are_dropped() -> None:
    rows = _Rows()
    for number in range(MAX_VERSIONS + 5):
        rows.time += SAME_VERSION_WINDOW
        await _save(rows, f"text {number}")
    assert len(rows.kept) == MAX_VERSIONS
    assert max(rows.kept) == MAX_VERSIONS + 6


async def test_finishing_closes_the_draft_and_keeps_its_slides() -> None:
    rows = _Rows()
    first = _drafts(rows)
    await first.finish((await first.open()).token, _slides("own"), "ana")
    assert rows.kinds() == [(1, VersionKind.FINISH.value)]
    await _save(rows, "mine")
    drafts = _drafts(rows)
    await drafts.finish((await drafts.open()).token, _slides("mine"), "ana")
    assert rows.draft is not None
    assert rows.draft.slides is None
    assert (await drafts.open()).slides == _slides("own")
    newest = await rows.newest()
    assert newest is not None
    assert (newest.kind, newest.slides) == (VersionKind.FINISH, _slides("mine"))


def test_what_is_not_a_slide_is_not_read() -> None:
    slide = SlideWork(
        2, {"pt": {"heading": "a"}}, {"pt": {"heading": 1}}, approved=True
    )
    assert slides_from_json([slide.as_json(), {"index": "2"}, 7]) == (slide,)
    assert slides_from_json({"index": 1}) == ()
