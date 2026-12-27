"""One approved carousel, a connected profile and a LinkedIn from memory."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from httpx import URL, AsyncClient, Response
from sqlalchemy import select, update

from rag_backend.domain.models import CarouselStatus, User
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CarouselProjectModel,
    LinkedInConnectionModel,
    LinkedInPostModel,
    NotificationModel,
)
from rag_backend.modules.linkedin import linkedin_tick, running_senders
from tests.integration.carousel_consolidation.helpers import (
    create_minimal_carousel_artifacts,
)
from tests.support.company_users import signed_in, stored_carousel
from tests.support.fake_linkedin import FakeLinkedIn

TEXT_PT = "Texto em português #IA"
TEXT_EN = "Text in English"
_CONNECTION = "/api/carousels/linkedin/connection"
_MODULE = "rag_backend.modules.linkedin"


def set_up(monkeypatch: pytest.MonkeyPatch, linkedin: FakeLinkedIn) -> None:
    """A deployment with the LinkedIn app, talking to ``linkedin``."""
    monkeypatch.setenv("LINKEDIN_CLIENT_ID", "id")
    monkeypatch.setenv("LINKEDIN_CLIENT_SECRET", "app-secret")
    monkeypatch.setenv("CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("CAROUSEL_PUBLIC_BASE_URL", "https://studio.test")
    for place in ("bootstrap", "api.router"):
        monkeypatch.setattr(f"{_MODULE}.{place}.linkedin_client", linkedin.client)
    get_settings.cache_clear()


@dataclass(frozen=True)
class Studio:
    """One person of a company, with one carousel."""

    client: AsyncClient
    linkedin: FakeLinkedIn
    user: User
    project_id: str
    headers: Mapping[str, str] = field(default_factory=dict)

    @property
    def path(self) -> str:
        return f"/api/carousels/{self.project_id}/publish/linkedin"

    async def start(self) -> str:
        """The secret that goes to LinkedIn."""
        answer = await self.client.post(f"{_CONNECTION}/start", headers=self.headers)
        assert answer.status_code == 200, answer.text
        return str(URL(answer.json()["address"]).params["state"])

    async def come_back(self, state: str) -> Response:
        return await self.client.put(
            _CONNECTION, json={"code": "c", "state": state}, headers=self.headers
        )

    async def connect(self) -> Response:
        return await self.come_back(await self.start())

    async def disconnect(self) -> Response:
        return await self.client.delete(_CONNECTION, headers=self.headers)

    async def shown(self, language: str = "pt") -> dict[str, object]:
        answer = await self.client.get(
            self.path, params={"language": language}, headers=self.headers
        )
        assert answer.status_code == 200, answer.text
        return dict(answer.json())

    async def post(self, language: str = "pt") -> dict[str, object]:
        """What the page shows of the post, once the senders are done."""
        await running_senders()
        return dict((await self.shown(language))["post"])

    async def publish(self, **body: object) -> Response:
        sent = {"language": "pt", "text": TEXT_PT, **body}
        return await self.client.post(self.path, json=sent, headers=self.headers)

    async def cancel(self, language: str = "pt") -> Response:
        return await self.client.delete(
            self.path, params={"language": language}, headers=self.headers
        )

    async def change(self, **values: object) -> None:
        """Change the carousel behind the page."""
        await run_update(
            update(CarouselProjectModel)
            .where(CarouselProjectModel.id == self.project_id)
            .values(**values)
        )

    async def change_post(self, **values: object) -> None:
        await run_update(
            update(LinkedInPostModel)
            .where(LinkedInPostModel.project_id == self.project_id)
            .values(**values)
        )

    async def notices(self) -> int:
        async with get_session_maker()() as session:
            rows = await session.scalars(
                select(NotificationModel.id).where(
                    NotificationModel.user_id == str(self.user.id),
                    NotificationModel.content_id == self.project_id,
                )
            )
            return len(rows.all())


async def run_update(statement: object) -> None:
    async with get_session_maker()() as session:
        await session.execute(statement)
        await session.commit()


async def stored_connection() -> LinkedInConnectionModel | None:
    async with get_session_maker()() as session:
        return await session.scalar(select(LinkedInConnectionModel))


async def worker_tick() -> int:
    """One step of the worker, with the posts it starts."""
    step = linkedin_tick(get_settings())
    assert step is not None
    async with get_session_maker()() as session:
        touched = await step.tick(session)
    await running_senders()
    return touched


async def studio_of(
    client: AsyncClient, linkedin: FakeLinkedIn, who: tuple[User, str | None, Path]
) -> Studio:
    """``who`` is the person, the company of the carousel and a folder for files."""
    user, company, folder = who
    project_id = await stored_carousel(company, user)
    files = str(folder / project_id)
    await create_minimal_carousel_artifacts(project_id, files)
    studio = Studio(client, linkedin, user, project_id, signed_in(user))
    await studio.change(
        workflow_status="approved_for_publish",
        status=CarouselStatus.COMPLETED.value,
        output_dir=files,
        title="Título",
        title_en="Title",
        linkedin_post_pt=TEXT_PT,
        linkedin_post_en=TEXT_EN,
    )
    return studio
