"""Ask for a new picture on one slide over HTTP, with a stand-in for both models.

Gherkin: tests/features/asked_pictures_ae0754.feature
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from uuid import UUID, uuid4

import pytest
from httpx import Response
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from PIL import Image

from rag_backend.api.dependencies import slide_picture_request
from rag_backend.api.dependencies.knowledge import get_container
from rag_backend.application.services.image_style_strategies import (
    IMAGE_STRATEGY_REGISTRY,
)
from rag_backend.domain.constants.carousel import (
    IMAGE_STYLE_CINEMATIC,
    IMAGE_STYLE_FLAT_EDITORIAL,
    VALID_IMAGE_STYLES,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from rag_backend.domain.models.picture_edit import PictureEdit
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import SlidePictureRequestModel
from rag_backend.modules.image_bridge.domain.models import (
    ImageBridgeJob,
    ImageBridgeJobStatus,
)
from rag_backend.modules.image_bridge.domain.tokens import token_digest
from rag_backend.modules.image_bridge.infrastructure.repository import (
    SqlImageBridgeJobRepository,
)
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

RED, BLUE = (220, 20, 20), (20, 20, 220)
NEW = {"mode": "new", "scene": "A nurse closes a window", "said": ""}
EDIT = {"mode": "edit", "scene": "Remove the coins", "said": ""}
ASK = {"mode": "ask", "scene": "", "said": "O que deve aparecer?"}
TOKEN = "t" * 43


def _png(color: tuple[int, int, int]) -> bytes:
    written = BytesIO()
    Image.new("RGB", (60, 90), color).save(written, "PNG")
    return written.getvalue()


@dataclass
class Painter:
    """Draws one colour, a little different each time; ``error`` makes it fail."""

    drawn: list[tuple[str, str | None]] = field(default_factory=list)
    edits: list[PictureEdit] = field(default_factory=list)
    error: Exception | None = None
    gate: asyncio.Event = field(default_factory=asyncio.Event)

    async def generate_image(
        self, prompt: str, output_path: str, size: str | None = None
    ) -> str:
        await self.gate.wait()
        if self.error is not None:
            raise self.error
        self.drawn.append((prompt, size))
        Path(output_path).write_bytes(_png((len(self.drawn), 90, 90)))
        return output_path

    async def edit_picture(self, edit: PictureEdit) -> bytes:
        self.edits.append(edit)
        await self.gate.wait()
        return _png((200, len(self.edits), 0))


@dataclass
class Designer:
    """The studio with its designer: the answers it gives and what it drew."""

    painter: Painter
    answers: list[str]


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """A file: one connection per session, as on the server.

    Pictures are drawn while the page is read. On a shared connection, a reader that
    closes takes back what the drawer has not committed yet.
    """
    return f"sqlite+aiosqlite:///{tmp_path / 'studio.db'}"


@pytest.fixture
def designer(monkeypatch: pytest.MonkeyPatch) -> Iterator[Designer]:
    painter = Painter()
    painter.gate.set()
    made = Designer(painter, [json.dumps(NEW)])

    def _container() -> SimpleNamespace:
        model = FakeListChatModel(responses=made.answers)
        return SimpleNamespace(
            fast_llm_service=lambda: SimpleNamespace(chat_model=model),
            carousel_openai_image_service=lambda: painter,
            carousel_repository=get_container().carousel_repository,
        )

    monkeypatch.setattr(slide_picture_request, "get_container", _container)
    yield made


async def _ask(page: Page, slide: int = 3, **more: object) -> Response:
    body = {
        "slide_index": slide,
        "wish": "Uma enfermeira fecha a janela",
        "style": IMAGE_STYLE_CINEMATIC,
        **more,
    }
    return await page.client.post(
        f"{page.url}/picture-requests", json=body, headers=page.headers
    )


async def _look(page: Page) -> Json:
    answer = await page.client.get(f"{page.url}/picture-requests", headers=page.headers)
    assert answer.status_code == 200, answer.text
    return cast(Json, answer.json())


async def _ended(page: Page, slide: int = 3) -> tuple[Json, int]:
    """What came of the request of ``slide``, and how many pictures are left."""
    for _ in range(80):
        seen = await _look(page)
        found = next(
            each
            for each in cast(list[Json], seen["requests"])
            if each["slide_index"] == slide
        )
        if found["state"] not in {"reading", "drawing"}:
            return found, cast(int, seen["left"])
        await asyncio.sleep(0.1)
    raise AssertionError(found)


def _code(answer: Response) -> str:
    assert answer.status_code == 422, answer.text
    return cast(str, answer.json()["detail"]["code"])


# Scenario: A new picture in another style
@pytest.mark.parametrize("finished", [False, True])
async def test_a_new_picture_waits_beside_the_slide(
    studio: Studio, designer: Designer, *, finished: bool
) -> None:
    page = await studio.page(None, finished=finished)
    if finished:
        _paint(studio.folder, "slide_3.jpg", RED)
    before = await page.load()

    started = await _ask(page)
    assert started.status_code == 202, started.text
    assert started.json()["requests"][0]["state"] == "reading"
    ready, left = await _ended(page)

    assert (ready["state"], ready["mode"], left) == ("ready", "new", 19)
    assert str(ready["small"]).startswith("data:image/webp;base64,")
    assert await page.load() == before
    saved = await page.put({
        "index": 3,
        "look": {"backdrop": {"picture": ready["picture"]}},
    })
    assert saved.status_code == 200, saved.text


# Scenario: A new picture in another style
async def test_every_style_can_be_asked(studio: Studio, designer: Designer) -> None:
    page = await studio.page(None)
    prompts = set()
    for style in sorted(VALID_IMAGE_STYLES):
        assert (await _ask(page, style=style)).status_code == 202
        ready, _left = await _ended(page)
        assert (ready["state"], ready["style"]) == ("ready", style)
        prompts.add(designer.painter.drawn[-1][0])
    assert len(prompts) == len(set(IMAGE_STRATEGY_REGISTRY.values()))
    assert all("A nurse closes a window" in prompt for prompt in prompts)
    assert (await _ask(page, style="oil_painting")).status_code == 422


# Scenario: The same picture with a small change
# Scenario: An asked picture is changed again
async def test_a_small_change_keeps_the_present_picture(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    designer.answers[:] = [json.dumps(EDIT)]
    assert (await _ask(page, wish="a mesma, só sem as moedas")).status_code == 202
    first, _left = await _ended(page)
    assert (first["state"], first["mode"]) == ("ready", "edit")
    assert designer.painter.drawn == []
    assert designer.painter.edits[0].source.name == "slide_3.jpg"

    asked = await _ask(page, wish="tira também o fundo", picture=first["picture"])
    assert asked.status_code == 202
    await _ended(page)
    changed = designer.painter.edits[1]
    assert changed.source.name == first["picture"]
    assert "Remove the coins" in changed.prompt


# Scenario: A small change in another style
async def test_another_style_goes_along_with_the_change(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    designer.answers[:] = [json.dumps(EDIT)]
    for style in (IMAGE_STYLE_FLAT_EDITORIAL, IMAGE_STYLE_CINEMATIC):
        assert (await _ask(page, style=style)).status_code == 202
        await _ended(page)
    own, other = (each.prompt for each in designer.painter.edits)
    assert "Then redraw the whole picture" not in own
    assert "Then redraw the whole picture" in other
    assert "cinema" in other.lower()


# Scenario: A small change on a photo somebody sent
async def test_a_sent_photo_is_never_changed(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    sent = await page.client.post(
        f"{page.url}/picture-choices/upload",
        files={"file": ("me.png", _png(BLUE), "image/png")},
        headers=page.headers,
    )
    designer.answers[:] = [json.dumps(EDIT)]
    assert (await _ask(page, picture=sent.json()["picture"])).status_code == 202
    told, left = await _ended(page)
    assert (told["state"], told["problem"]) == ("question", "picture_not_drawn_here")
    assert (designer.painter.edits, designer.painter.drawn, left) == ([], [], 20)


# Scenario: A small change on a photo somebody sent
async def test_a_chosen_copy_of_a_drawn_picture_can_be_changed(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    _paint(studio.folder, "slide_5.jpg", BLUE)
    copied = await page.client.post(
        f"{page.url}/picture-choices",
        json={"carousel_id": page.project_id, "name": "slide_5.jpg"},
        headers=page.headers,
    )
    designer.answers[:] = [json.dumps(EDIT)]
    assert (await _ask(page, picture=copied.json()["picture"])).status_code == 202
    ready, _left = await _ended(page)
    assert ready["state"] == "ready"
    assert designer.painter.edits[0].source.name == "slide_5.jpg"


# Scenario: A part of the wish is not done
async def test_what_was_not_done_is_said(studio: Studio, designer: Designer) -> None:
    page = await studio.page(None)
    said = "Não invento imagens de pessoas reais."
    designer.answers[:] = [json.dumps({**NEW, "said": said})]
    await _ask(page)
    ready, _left = await _ended(page)
    assert (ready["state"], ready["said"]) == ("ready", said)


# Scenario: The wish is unclear
async def test_a_question_draws_and_counts_nothing(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    designer.answers[:] = [json.dumps(ASK)]
    await _ask(page, wish="hmm")
    asked, left = await _ended(page)
    assert (asked["state"], asked["said"], left) == ("question", ASK["said"], 20)
    assert designer.painter.drawn == []


# Scenario: The picture cannot be drawn
@pytest.mark.parametrize(
    ("answer", "error", "problem"),
    [
        ("no json", None, "wish_not_read"),
        (json.dumps(NEW), RuntimeError("no service"), "not_drawn"),
    ],
)
async def test_a_failure_says_why_and_counts_nothing(
    studio: Studio,
    designer: Designer,
    answer: str,
    error: Exception | None,
    problem: str,
) -> None:
    page = await studio.page(None)
    designer.answers[:], designer.painter.error = [answer], error
    await _ask(page)
    failed, left = await _ended(page)
    assert (failed["state"], failed["problem"], left) == ("failed", problem, 20)


def _paint(folder: Path, name: str, color: tuple[int, int, int]) -> None:
    file = folder / "images" / name
    file.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (80, 100), color).save(file, "JPEG")


async def _stored(page: Page, count: int = 1, **more: object) -> None:
    now = datetime.now(UTC)
    values = {
        "project_id": page.project_id,
        "slide_index": 3,
        "state": "ready",
        "wish": "x",
        "style": IMAGE_STYLE_CINEMATIC,
        "scene": "",
        "said": "",
        "created_at": now,
        "beat_at": now,
        **more,
    }
    async with get_session_maker()() as session:
        for _ in range(count):
            session.add(SlidePictureRequestModel(id=str(uuid4()), **values))
        await session.commit()


# Scenario: The server restarts meanwhile
async def test_a_silent_request_is_told_as_interrupted(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    silent = datetime.now(UTC) - timedelta(minutes=3)
    await _stored(page, state="drawing", beat_at=silent)
    seen = cast(list[Json], (await _look(page))["requests"])
    assert [(each["state"], each["problem"]) for each in seen] == [
        ("failed", "interrupted")
    ]
    assert (await _ask(page)).status_code == 202
    await _ended(page)


# Scenario: Too many at once
async def test_too_many_pictures_are_refused(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    designer.painter.gate.clear()
    for slide in (3, 4, 5):
        assert (await _ask(page, slide)).status_code == 202
    assert _code(await _ask(page, 3)) == "picture_under_way"
    assert _code(await _ask(page, 6)) == "too_many_pictures_waiting"
    designer.painter.gate.set()
    for slide in (3, 4, 5):
        await _ended(page, slide)
    await _stored(page, 17)
    assert (await _look(page))["left"] == 0
    assert _code(await _ask(page, 6)) == "no_pictures_left"


# Scenario: Too many at once
async def test_failures_have_a_limit_too(studio: Studio, designer: Designer) -> None:
    page = await studio.page(None)
    await _stored(page, 60, state="failed")
    assert _code(await _ask(page)) == "no_pictures_left"


# Scenario: Slides without pictures
async def test_no_picture_before_the_pictures_or_for_a_template_without(
    studio: Studio, designer: Designer
) -> None:
    early = await studio.page(None, phase=PHASE_CONTENT)
    assert _code(await _ask(early)) == "waiting_for_pictures"
    paper = await studio.page(TEST_COMPANY)
    assert _code(await _ask(paper)) == "template_draws_its_own"
    page = await studio.page(None)
    assert _code(await _ask(page, 99)) == "unknown_text"


# Scenario: The carousel of another company
async def test_nobody_else_asks_or_reads(studio: Studio, designer: Designer) -> None:
    page = await studio.page(None)
    other = replace(page, headers=await studio.people(NEW_COMPANY))
    assert (await _ask(other)).status_code in {403, 404}
    answer = await page.client.get(
        f"{page.url}/picture-requests", headers=other.headers
    )
    assert answer.status_code in {403, 404}
    assert (await page.client.get(f"{page.url}/picture-requests")).status_code in {
        401,
        403,
    }


# Scenario: The image service fetches the picture it changes
async def test_the_bridge_gets_the_picture_only_meanwhile(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None)
    designer.answers[:] = [json.dumps(EDIT)]
    designer.painter.gate.clear()
    asked = await _ask(page)
    job_id = UUID(asked.json()["requests"][0]["id"])
    while not designer.painter.edits:
        await asyncio.sleep(0.02)
    now = datetime.now(UTC)
    await SqlImageBridgeJobRepository(get_session_maker).create(
        ImageBridgeJob(
            id=job_id,
            status=ImageBridgeJobStatus.PENDING,
            size="1024x1536",
            token_sha256=token_digest(TOKEN),
            created_at=now,
            expires_at=now + timedelta(minutes=5),
        )
    )

    async def _fetch(index: int, token: str = TOKEN) -> Response:
        return await page.client.get(
            f"/api/v1/image-bridge/jobs/{job_id}/inputs/{index}",
            headers={"X-Image-Bridge-Token": token},
        )

    picture = await _fetch(0)
    assert picture.status_code == 200
    assert Image.open(BytesIO(picture.content)).format == "PNG"
    assert (await _fetch(1)).status_code == 404
    assert (await _fetch(0, "wrong")).status_code == 404
    designer.painter.gate.set()
    await _ended(page)
    assert (await _fetch(0)).status_code == 404


# Scenario: A large photo is sent
async def test_a_large_photo_is_kept_in_the_size_of_the_files(
    studio: Studio,
) -> None:
    page = await studio.page(None)
    written = BytesIO()
    Image.new("RGB", (4000, 3000), RED).save(written, "JPEG")
    sent = await page.client.post(
        f"{page.url}/picture-choices/upload",
        files={"file": ("me.jpg", written.getvalue(), "image/jpeg")},
        headers=page.headers,
    )
    kept = studio.folder / "images" / "chosen" / sent.json()["picture"]
    with Image.open(kept) as picture:
        assert picture.size == (3600, 2700)


async def test_an_endless_offset_is_refused(studio: Studio) -> None:
    page = await studio.page(None)
    answer = await page.client.get(
        f"{page.url}/picture-choices",
        params={"source": "other_carousels", "offset": 10**30},
        headers=page.headers,
    )
    assert answer.status_code == 422


# Scenario: Finished slides whose pictures are gone
async def test_a_finished_slide_gets_a_picture_when_all_are_gone(
    studio: Studio, designer: Designer
) -> None:
    page = await studio.page(None, finished=True)
    (studio.folder / "images").mkdir()
    asked = await _ask(page)
    assert asked.status_code == 202, asked.text
    ended, _ = await _ended(page)
    assert ended["state"] == "ready"
