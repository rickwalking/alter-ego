"""Companies with a studio, a connection and an approved carousel, and the worker."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy import select, update

from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CarouselProjectModel,
    CarouselSlideModel,
    CompanyChannelModel,
    CompanyPublicationModel,
)
from rag_backend.modules.company_channels.posting import CompanyPosts
from tests.support.fake_instagram import OWNER_ACCOUNT, OWNER_TOKEN, FakeInstagram
from tests.support.slide_editor_pages import Json
from tests.support.studio_company import Made, studio_company

CONNECTION = "/api/business-profile/instagram"
CAROUSELS = "/api/carousels"
SITE = "https://site.test"
CAPTION = "Pão quente às seis da manhã. #pao"
SLIDES = 3
_SIZE = (1080, 1350)


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """A file, so several sessions can be open at once, as on the server."""
    return f"sqlite+aiosqlite:///{tmp_path}/channels.db"


@pytest.fixture
def channels(
    companies: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[Path]:
    """A server with a key for the tokens, and with an Instagram token of its owner."""
    del companies
    monkeypatch.setenv("CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("META_IG_ACCESS_TOKEN", OWNER_TOKEN)
    monkeypatch.setenv("META_IG_USER_ID", OWNER_ACCOUNT)
    monkeypatch.setenv("CAROUSEL_PUBLIC_BASE_URL", SITE)
    get_settings.cache_clear()
    yield tmp_path / "output"
    get_settings.cache_clear()


@dataclass(frozen=True)
class Connected:
    """A company, its token and the id of its account."""

    made: Made
    token: str
    account_id: str

    @property
    def key(self) -> str:
        return self.made.key

    @property
    def headers(self) -> dict[str, str]:
        return self.made.headers


async def connect(
    client: AsyncClient, headers: dict[str, str], token: str, account_id: str
) -> Response:
    body = {"token": token, "account_id": account_id}
    return await client.put(CONNECTION, json=body, headers=headers)


async def connected(
    client: AsyncClient, fake: FakeInstagram, token: str, account_id: str
) -> Connected:
    """A new company of the studio with its own account connected."""
    made = await studio_company(client)
    fake.account(token, account_id, f"conta.{account_id}")
    answer = await connect(client, made.headers, token, account_id)
    assert answer.status_code == 200, answer.text
    return Connected(made, token, account_id)


def draw(folder: Path) -> None:
    """The finished slides and the PDF of a carousel."""
    hd = folder / "pt" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    pages = [Image.new("RGB", _SIZE, (40 * number, 90, 60)) for number in range(SLIDES)]
    for number, page in enumerate(pages, start=1):
        page.save(folder / "pt" / f"slide_{number}.jpg")
        page.resize((_SIZE[0] * 2, _SIZE[1] * 2)).save(hd / f"slide_{number}.jpg")
    pages[0].save(
        folder / "pt" / "carousel.pdf", save_all=True, append_images=pages[1:]
    )


async def change_carousel(carousel: str, **values: object) -> None:
    async with get_session_maker()() as session:
        await session.execute(
            update(CarouselProjectModel)
            .where(CarouselProjectModel.id == carousel)
            .values(**values)
        )
        await session.commit()


async def finished(
    client: AsyncClient, headers: dict[str, str], folder: Path, **values: object
) -> str:
    """A carousel made in the studio of ``headers``, drawn and, as usual, approved."""
    body = {
        "topic": "Pão em casa",
        "audience": "Quem começa",
        "niche": "Padaria",
        "content_mode": "educational",
    }
    made = await client.post(CAROUSELS, json=body, headers=headers)
    assert made.status_code == 201, made.text
    carousel = str(made.json()["id"])
    draw(folder / carousel)
    async with get_session_maker()() as session:
        session.add_all([
            CarouselSlideModel(
                project_id=carousel,
                slide_number=number,
                slide_type="content",
                heading=f"Passo {number}",
                body="Texto",
            )
            for number in range(1, SLIDES + 1)
        ])
        await session.commit()
    ready: dict[str, object] = {
        "output_dir": str(folder / carousel),
        "status": "completed",
        "workflow_status": WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
        "caption": CAPTION,
        "generate_images": 0,
    }
    await change_carousel(carousel, **{**ready, **values})
    return carousel


def publication_url(carousel: str) -> str:
    return f"{CAROUSELS}/{carousel}/company-instagram"


async def publish(
    client: AsyncClient, headers: dict[str, str], carousel: str
) -> Response:
    return await client.post(publication_url(carousel), headers=headers)


async def state_of(client: AsyncClient, headers: dict[str, str], carousel: str) -> Json:
    answer = await client.get(publication_url(carousel), headers=headers)
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


async def work() -> int:
    """One round of the worker's posting step, as after a start of the server."""
    return await CompanyPosts(get_session_maker(), get_settings()).run_due()


async def rewind(carousel: str, by: timedelta) -> None:
    """As if ``by`` had passed since the post was asked for or taken."""
    async with get_session_maker()() as session:
        row = await session.scalar(
            select(CompanyPublicationModel).where(
                CompanyPublicationModel.carousel_project_id == carousel
            )
        )
        assert row is not None
        for name in ("due_at", "claimed_at"):
            moment = getattr(row, name)
            if moment is not None:
                setattr(row, name, moment - by)
        await session.commit()


async def change_connection(company: str, **values: object) -> None:
    async with get_session_maker()() as session:
        await session.execute(
            update(CompanyChannelModel)
            .where(CompanyChannelModel.company_key == company)
            .values(**values)
        )
        await session.commit()


async def connection_row(company: str) -> CompanyChannelModel | None:
    async with get_session_maker()() as session:
        return await session.get(CompanyChannelModel, (company, "instagram"))


def later(**by: float) -> str:
    """A time from now, as the page sends it."""
    return (datetime.now(UTC) + timedelta(**by)).isoformat()


__all__ = [
    "CAPTION",
    "CAROUSELS",
    "CONNECTION",
    "SITE",
    "SLIDES",
    "Connected",
    "change_carousel",
    "change_connection",
    "channels",
    "connect",
    "connected",
    "connection_row",
    "database_url",
    "finished",
    "later",
    "publication_url",
    "publish",
    "rewind",
    "state_of",
    "work",
]
