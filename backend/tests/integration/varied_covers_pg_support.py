"""The real stack behind the varied covers tests, on Postgres.

Feature: tests/features/autopilot_varied_covers_ae0689.feature. Only the chat
model, the image bridge and the scheduling of the background task are stubbed.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager, nullcontext
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rag_backend.agents import cover_prompt_prompts
from rag_backend.application.services.carousel import cover_generation_tasks
from rag_backend.domain.constants.creator_asset import build_creator_asset_filename
from rag_backend.domain.models.cover_scene import CoverScene
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database import config as db_config
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCoverSceneModel,
    UserModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.carousel_creator_asset import (
    CarouselCreatorAssetModel,
)
from rag_backend.infrastructure.external import chat_model_factory
from rag_backend.modules.editorial.infrastructure import (
    carousel_cover_autoselect,
    carousel_cover_autostart,
    cover_preview,
)
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    CarouselAutomationAcl,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_autostart import (
    schedule_autopilot_cover,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    CoverRunWiring,
)
from rag_backend.modules.editorial.infrastructure.cover_history import CoverHistory
from tests.integration.cover_generation_support import FakeEditor, cover_png
from tests.integration.pg_schema_support import isolated_schema
from tests.integration.test_autopilot_cover_autostart_pg_ae0581 import _tables
from tests.unit.llm_fakes_ae0391 import FakeChat

TOPIC = "Agentes de IA em produção"
IDEAS = (
    {
        "location": "feira livre coberta",
        "wardrobe": "camisa de linho verde-oliva",
        "pose": "caminhando com uma sacola de papel",
        "angle": "corpo inteiro, 35mm, altura dos olhos",
        "light": "sol da manhã entre os toldos",
        "prompt": (
            "Corpo inteiro em 35mm numa feira livre coberta, caminhando com uma sacola "
            "de papel cheia de pequenos robôs de brinquedo, camisa de linho "
            "verde-oliva, sol da manhã entre os toldos, espaço vazio no alto"
        ),
    },
    {
        "location": "plataforma de metrô vazia",
        "wardrobe": "suéter de tricô mostarda",
        "pose": "encostado numa coluna, olhando o celular",
        "angle": "meio corpo, 50mm, leve contra-plongée",
        "light": "neon frio e lâmpadas quentes à noite",
        "prompt": (
            "Meio corpo em 50mm numa plataforma de metrô vazia, encostado numa coluna "
            "e olhando no celular um assistente de conversa, suéter de tricô mostarda, "
            "neon frio à noite, parede lisa no alto"
        ),
    },
    {
        "location": "terraço com vista da cidade",
        "wardrobe": "camiseta lisa azul-índigo de algodão",
        "pose": "apontando para um quadro branco",
        "angle": "plano americano, 35mm, lateral",
        "light": "hora dourada em contraluz",
        "prompt": (
            "Plano americano em 35mm num terraço, apontando para um quadro branco com "
            "caixas e setas, camiseta lisa azul-índigo de algodão, hora dourada em "
            "contraluz, céu limpo no alto"
        ),
    },
)

_ANSWER = json.dumps({"ideas": list(IDEAS)})


@dataclass
class CoverStack:
    engine: AsyncEngine
    assets: Path
    editor: FakeEditor = field(default_factory=FakeEditor)
    tasks: list[Callable[[], object]] = field(default_factory=list)
    prompts: list[str] = field(default_factory=list)
    answer: Callable[[str], str] = lambda _prompt: _ANSWER

    @property
    def sessions(self) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(self.engine, expire_on_commit=False)

    def reply(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answer(prompt)

    async def owner(self, photos: int, name: str = "Fulano Sobrenome") -> str:
        """A new owner with ``photos`` library photos."""
        owner_id = str(uuid4())
        async with self.sessions() as session:
            session.add(
                UserModel(
                    id=owner_id,
                    email=f"{owner_id}@pg.test",
                    full_name=name,
                    hashed_password="x",
                    role="editor",
                )
            )
            await session.flush()
            for _ in range(photos):
                digest = hashlib.sha256(uuid4().bytes).hexdigest()
                session.add(
                    CarouselCreatorAssetModel(
                        id=str(uuid4()),
                        owner_id=owner_id,
                        content_sha256=digest,
                        media_type="image/webp",
                        width=1080,
                        height=1350,
                        relative_path=f"{owner_id}/{digest}.webp",
                        role="hook",
                    )
                )
                path = self.assets / build_creator_asset_filename(digest)
                path.write_bytes(cover_png())
            await session.commit()
        return owner_id

    async def carousel(self, owner_id: str, company: str | None = None) -> str:
        project_id = str(uuid4())
        async with self.sessions() as session:
            session.add(
                CarouselProjectModel(
                    id=project_id,
                    topic=TOPIC,
                    audience="Devs",
                    niche="IA",
                    owner_id=owner_id,
                    content_mode="pov",
                    business_profile_key=company,
                )
            )
            await session.commit()
        return project_id

    async def move(self, project_id: str, company: str) -> None:
        """Hand the carousel to another company."""
        async with self.sessions() as session:
            await session.execute(
                update(CarouselProjectModel)
                .where(CarouselProjectModel.id == project_id)
                .values(business_profile_key=company)
            )
            await session.commit()

    async def start(self, project_id: str) -> str:
        """An automatic cover; the generation id."""
        async with self.sessions() as session:
            outcome = await schedule_autopilot_cover(session, project_id)
        assert outcome.scheduled, outcome.reason
        return outcome.generation_id

    async def run(self, project_id: str) -> CarouselCoverGenerationModel:
        """An automatic cover, with its background task; the settled row."""
        generation_id = await self.start(project_id)
        await self.tasks.pop()()
        return await self.row(generation_id)

    async def row(self, generation_id: str) -> CarouselCoverGenerationModel:
        async with self.sessions() as session:
            row = await session.get(CarouselCoverGenerationModel, generation_id)
        assert row is not None
        return row

    async def scenes(self) -> int:
        async with self.sessions() as session:
            count = select(func.count()).select_from(CarouselCoverSceneModel)
            return int(await session.scalar(count) or 0)

    async def latest(self, project_id: str) -> tuple[CoverScene, ...]:
        async with self.sessions() as session:
            project = await CarouselAutomationAcl(session).load_project(project_id)
            assert project is not None
            return await CoverHistory(session).latest_scenes(project)


@contextmanager
def _assets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    root = tmp_path / "assets"
    root.mkdir()
    monkeypatch.setenv("CAROUSEL_CREATOR_ASSETS_DIR", str(root))
    monkeypatch.setenv("CAROUSEL_OUTPUT_DIR", str(tmp_path / "out"))
    get_settings.cache_clear()
    yield root
    get_settings.cache_clear()


@asynccontextmanager
async def cover_stack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[CoverStack]:
    """The isolated database, the fake model and bridge, captured tasks."""
    with _assets(tmp_path, monkeypatch) as assets:
        async with isolated_schema(_tables()) as engine:
            made = CoverStack(engine=engine, assets=assets)
            _install(made, monkeypatch)
            yield made


def _install(made: CoverStack, monkeypatch: pytest.MonkeyPatch) -> None:
    factory = made.sessions

    def _wiring(render: Callable[[str], str]) -> CoverRunWiring:
        return CoverRunWiring(
            editor=made.editor, render_prompt=render, now=lambda: datetime.now(UTC)
        )

    async def _no_selection(_selection: object) -> None:
        return None

    monkeypatch.setattr(db_config, "get_session_maker", lambda: factory)
    monkeypatch.setattr(carousel_cover_autostart, "cover_run_wiring", _wiring)
    monkeypatch.setattr(cover_preview, "cover_run_wiring", _wiring)
    monkeypatch.setattr(carousel_cover_autoselect, "_select", _no_selection)
    monkeypatch.setattr(
        cover_generation_tasks,
        "schedule_cover_generation",
        lambda task, _generation_id: made.tasks.append(task),
    )
    monkeypatch.setattr(
        chat_model_factory,
        "build_chat_model",
        lambda _settings, _role: FakeChat(reply=made.reply),
    )
    monkeypatch.setattr(
        cover_prompt_prompts, "propagate_attributes", lambda **_: nullcontext()
    )
