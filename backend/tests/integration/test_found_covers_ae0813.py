"""Found covers with their database, their files and the topics API.

Gherkin: tests/features/found_covers_ae0813.feature
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_cover import CoverAssetError, SlideCover
from rag_backend.infrastructure.database.creator_asset_repository import (
    PostgresCreatorAssetRepository,
)
from rag_backend.infrastructure.external import chat_model_factory
from rag_backend.modules.autopilot.bootstrap_found_cover import found_covers
from rag_backend.modules.autopilot.domain.found_cover import KeywordSet
from rag_backend.modules.autopilot.domain.found_cover_state import (
    CoverChoice,
    FoundCover,
)
from rag_backend.modules.autopilot.infrastructure import cover_eye
from rag_backend.modules.autopilot.infrastructure.cover_studio import (
    EditorialCoverStudio,
    ProjectSlideOne,
)
from rag_backend.modules.autopilot.infrastructure.found_cover_models import (
    AutopilotFoundCoverModel,
)
from rag_backend.modules.autopilot.infrastructure.found_cover_store import (
    SqlFoundCovers,
)
from rag_backend.modules.autopilot.infrastructure.intake_store import (
    SqlAlchemyTopicIntakeStore,
)
from rag_backend.modules.autopilot.infrastructure.repository import (
    SqlAlchemyAutopilotRepository,
)
from rag_backend.modules.editorial.public import CarouselAutomationAcl
from rag_backend.modules.slide_editor import public as slide_editor
from rag_backend.modules.slide_editor.application.photo_shelf import (
    PhotoMemory,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.photo import Photo, PhotoFile, PhotoSource
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from tests.integration.autopilot_topic_support import (
    _AS_OF,
    _PATH,
    _URL_A,
    _URL_B,
    _client,
    _Clock,
    _headers,
    _serve,
    _topic,
    configured_key,
)
from tests.integration.test_cover_seam_ae0418 import _OWNER, _seed_owner
from tests.support.found_covers import CHIP, CREDIT, SUBJECT, photo_name, run_of, topic
from tests.support.photo_answers import picture
from tests.support.scripted_chat_model import ScriptedChatModel

_ = configured_key
pytestmark = pytest.mark.integration
WISH = {"keywords": [{"pt": "placa de vídeo", "en": "GPU"}]}


async def _post(
    tmp_path: Path, *topics: dict[str, object]
) -> tuple[int, dict[str, list[dict[str, object]]], list[AutopilotFoundCoverModel]]:
    async for client, engine in _client(tmp_path / "t.db", _Clock(_AS_OF)):
        await _serve(engine, (_URL_A, _URL_B), _AS_OF)
        response = await client.post(
            _PATH, headers=_headers(), json={"topics": [*topics]}
        )
        async with async_sessionmaker(engine)() as session:
            rows = [*await session.scalars(select(AutopilotFoundCoverModel))]
    return response.status_code, response.json(), rows


# Scenario: A topic asks for a found cover with searches in both languages
@pytest.mark.asyncio
@pytest.mark.usefixtures("configured_key")
async def test_the_searches_of_a_topic_are_kept(tmp_path: Path) -> None:
    wished = {**_topic("Chips", _URL_A, 90), "cover_search": WISH}
    status, body, rows = await _post(tmp_path, wished)
    assert (status, len(body["accepted"])) == (200, 1)
    assert [row.keywords for row in rows] == [WISH["keywords"]]


# Scenario: A topic without the new field is accepted as before
@pytest.mark.asyncio
@pytest.mark.usefixtures("configured_key")
async def test_an_old_client_changes_nothing(tmp_path: Path) -> None:
    status, body, rows = await _post(tmp_path, _topic("Chips", _URL_A, 90))
    assert (status, len(body["accepted"]), rows) == (200, 1, [])


# Scenario Outline: A search that is not plain words rejects that topic only
@pytest.mark.asyncio
@pytest.mark.usefixtures("configured_key")
@pytest.mark.parametrize("words", ["https://example.com", "   "])
async def test_words_that_are_none_reject_one_topic(tmp_path: Path, words: str) -> None:
    bad = {"keywords": [*WISH["keywords"], {"pt": "chip", "en": words}]}
    status, body, rows = await _post(
        tmp_path,
        {**_topic("Chips", _URL_A, 90), "cover_search": bad},
        _topic("Agents", _URL_B, 70),
    )
    assert (status, len(body["accepted"]), rows) == (200, 1, [])
    refused = body["rejected"][0]
    assert refused["reason"] == "cover_keywords_invalid"
    assert refused["field"] == "cover_search.keywords[1].en"


# Scenario: Too many or too long searches are refused for the batch
@pytest.mark.asyncio
@pytest.mark.usefixtures("configured_key")
@pytest.mark.parametrize(
    "wish",
    [
        {"keywords": WISH["keywords"] * 5},
        {"keywords": []},
        {"keywords": [{"pt": "x" * 61, "en": "chip"}]},
        {"keywords": [{"en": "chip"}]},
        {**WISH, "url": "https://example.com"},
    ],
)
async def test_a_wish_out_of_bounds_is_refused(
    tmp_path: Path, wish: dict[str, object]
) -> None:
    wished = {**_topic("Chips", _URL_A, 90), "cover_search": wish}
    status, _body, rows = await _post(tmp_path, wished)
    assert (status, rows) == (422, [])


class _Same:
    """Gives the test's own session and leaves it open."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def __aenter__(self) -> AsyncSession:
        return self._session

    async def __aexit__(self, *_exc: object) -> None:
        return None


def _sessions(session: AsyncSession) -> Callable[[], _Same]:
    return lambda: _Same(session)


@pytest.mark.asyncio
async def test_what_a_topic_knows_is_kept(db_session: AsyncSession) -> None:
    intake = SqlAlchemyTopicIntakeStore(db_session)
    wished = topic(cover_keywords=(CHIP,))
    assert await intake.add_candidate(wished)
    topics = SqlAlchemyAutopilotRepository(db_session)
    read = await topics.get_topic(wished.candidate_id)
    assert read is not None
    assert read.cover_keywords == (CHIP,)

    store = SqlFoundCovers(_sessions(db_session))
    known = await store.get(wished.candidate_id)
    assert known == FoundCover(topic_id=wished.candidate_id, keywords=(CHIP,))
    assert await store.shown_lately() == frozenset()
    one, two, three = (photo_name(name) for name in ("a", "b", "c"))
    shown = SlideCover(
        asset_id=uuid4(), kind="photo", staged_path="assets/a.webp", photo=CREDIT
    )
    changed = replace(
        known,
        searched=True,
        photos=(one, two, three),
        shown=1,
        switches=1,
        choice=CoverChoice.PHOTO,
        photo=shown,
        designed=replace(shown, kind="designed", photo=None),
    )
    await store.save(changed)
    db_session.expire_all()
    assert await store.get(wished.candidate_id) == changed
    assert await store.shown_lately() == {one, two}

    await intake.remove_candidate(wished.candidate_id)
    empty = await store.get(wished.candidate_id)
    assert empty == FoundCover(topic_id=wished.candidate_id)


class _Library:
    """One photo that a slide can use, with or without a free licence."""

    def __init__(self, size: tuple[int, int] = (1600, 2000)) -> None:
        file = PhotoFile("https://x.test/a.jpg", "image/jpeg", size)
        self.known: Photo | None = Photo(
            "File:Acme GPU.jpg", CREDIT, picture(), file, "File:Acme GPU.jpg"
        )
        self.size = size

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        del words, offset
        return FoundPhotos([self.known] if self.known else [], None)

    async def photo(self, title: str, width: int) -> Photo | None:
        del title, width
        return self.known

    async def content(self, photo: Photo) -> bytes | None:
        del photo
        return picture(self.size)


async def _same_words(typed: str) -> PhotoWords:
    return PhotoWords(typed)


def _shelf(library: _Library) -> PhotoShelf:
    return PhotoShelf({PhotoSource.COMMONS: library}, _same_words, PhotoMemory())


def _studio(
    session: AsyncSession, library: _Library, *, for_company: bool = False
) -> EditorialCoverStudio:
    return EditorialCoverStudio(
        _sessions(session), _shelf(library), for_company=for_company
    )


@pytest.mark.asyncio
@pytest.mark.usefixtures("asset_dirs")
async def test_a_photo_is_kept_with_its_credit(db_session: AsyncSession) -> None:
    await _seed_owner(db_session)
    library = _Library()
    kept = await _studio(db_session, library).take(photo_name("x"), _OWNER)
    assert kept is not None
    assert (kept.kind, kept.photo) == ("photo", CREDIT)
    asset = await PostgresCreatorAssetRepository(db_session).get_by_id(kept.asset_id)
    assert asset is not None
    assert (asset.width, asset.height) == (1080, 1350)

    library.known = None
    assert await _studio(db_session, library).take(photo_name("x"), _OWNER) is None
    small = _Library((300, 380))
    assert await _studio(db_session, small).take(photo_name("x"), _OWNER) is None


@pytest.mark.asyncio
@pytest.mark.usefixtures("asset_dirs")
async def test_a_company_has_no_photo_of_a_person(db_session: AsyncSession) -> None:
    await _seed_owner(db_session)
    person = _studio(db_session, _Library())
    assert await person.own_photo(_OWNER) is None
    drawn = await person.draw(replace(SUBJECT, owner_id=_OWNER))
    assert (drawn.kind, drawn.photo) == ("designed", None)
    company = _studio(db_session, _Library(), for_company=True)
    assert await company.own_photo(_OWNER) is None


def _wired(monkeypatch: pytest.MonkeyPatch, library: _Library) -> ScriptedChatModel:
    """The real composition with one library and a model that likes its photo."""
    monkeypatch.setattr(slide_editor, "photo_shelf", lambda: _shelf(library))
    monkeypatch.setattr(cover_eye.secrets, "randbelow", lambda _below: 0)
    seen = {
        "n": 2,
        "shows": "a GPU",
        "medium": "photo",
        "people": "none",
        "faces": 0,
        "link": "same",
        "cover": 9,
    }
    answer = json.dumps({"sign": "1000", "pictures": [seen]})
    model = ScriptedChatModel(replies=[AIMessage(content=answer)])
    monkeypatch.setattr(
        chat_model_factory,
        "build_role_models",
        lambda _settings: SimpleNamespace(fast=model),
    )
    return model


@pytest.mark.asyncio
@pytest.mark.usefixtures("asset_dirs")
async def test_a_news_run_gets_a_real_photo(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    from rag_backend.infrastructure.config.settings import get_settings

    await _seed_owner(db_session)
    monkeypatch.setattr(get_settings(), "autopilot_owner_user_id", _OWNER)
    model = _wired(monkeypatch, _Library())
    wished = topic(cover_keywords=(KeywordSet(pt="GPU", en="GPU"),))
    assert await SqlAlchemyTopicIntakeStore(db_session).add_candidate(wished)

    covers = found_covers(db_session, _sessions(db_session))
    shown = await covers.chosen_cover(run_of(wished))
    assert shown is not None
    assert (shown.kind, shown.photo) == ("photo", CREDIT)
    assert len(model.seen) == 1

    acl = CarouselAutomationAcl(db_session)
    project_id = await acl.create_project(
        CarouselProject(
            topic="T", audience="A", niche="N", owner_id=_OWNER, slide_cover=shown
        )
    )
    assert await ProjectSlideOne(db_session).cover_of(project_id) == shown
    offer = await covers.found_offer(run_of(wished, project=project_id))
    assert offer is not None
    assert offer.photo == CREDIT


@pytest.mark.asyncio
@pytest.mark.usefixtures("asset_dirs")
@pytest.mark.parametrize("kind", ["photo", "designed"])
async def test_a_found_cover_is_never_dropped_for_a_person(
    db_session: AsyncSession, kind: str
) -> None:
    await _seed_owner(db_session)
    gone = SlideCover(
        asset_id=uuid4(),
        kind=kind,
        staged_path="assets/gone.webp",
        photo=CREDIT if kind == "photo" else None,
    )
    project = CarouselProject(
        topic="T", audience="A", niche="N", owner_id=_OWNER, slide_cover=gone
    )
    with pytest.raises(CoverAssetError):
        await CarouselAutomationAcl(db_session).create_project(project)
