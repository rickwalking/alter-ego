"""The scene of an automatic cover, written in its background task.

``scened_cover`` runs before the bridge job: it reads the latest scenes, asks
the "Mais ideias" service for one away from them and keeps it with the
generation. The run that asked for the cover never waits for it. On any
failure (no model, no answer in time, no usable scene, a database error) the
cover is generated from the title, with the instruction it always had.

The agents layer and the chat model are imported lazily, like the other
background wiring of this module.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace

import structlog

from rag_backend.application.services.carousel.cover_generation import (
    CoverGenerationRun,
    prompt_digest,
)
from rag_backend.application.services.carousel.cover_prompt_ideas_service import (
    CoverIdeasPorts,
    CoverIdeasRequest,
    CoverPromptIdeasService,
)
from rag_backend.application.services.carousel.cover_scene_rules import SceneRules
from rag_backend.domain.constants.cover_prompt_ideas import IdeaLocale
from rag_backend.domain.constants.cover_scene import (
    LOG_COVER_SCENE,
    LOG_COVER_SCENE_FAILED,
    LOG_COVER_SCENE_FALLBACK,
    LOG_COVER_SCENE_WRITTEN,
    SCENE_TIMEOUT_SECONDS,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.cover_generation import CoverGenerationStatus
from rag_backend.domain.models.cover_scene import CoverScene
from rag_backend.modules.editorial.infrastructure.carousel_cover_autoselect import (
    selecting_cover_task,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    CoverRunWiring,
)

logger = structlog.get_logger(__name__)


@dataclass(frozen=True, kw_only=True)
class SceneBrief:
    """The topic to show, the carousel it is for and what to stay away from."""

    project: CarouselProject
    topic: str
    rules: SceneRules


def scene_service(brief: SceneBrief) -> CoverPromptIdeasService:
    """The "Mais ideias" service with the scene prompt, trace and time limit."""
    from rag_backend.agents.cover_prompt_prompts import (
        CoverIdeasCompletion,
        cover_scene_prompt,
        cover_scene_trace,
    )
    from rag_backend.infrastructure.config.llm_routing_constants import LLM_ROLE_FAST
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.infrastructure.external.chat_model_factory import build_chat_model

    return CoverPromptIdeasService(
        CoverIdeasPorts(
            llm=CoverIdeasCompletion(build_chat_model(get_settings(), LLM_ROLE_FAST)),
            render_prompt=cover_scene_prompt(brief.rules.latest),
            trace=cover_scene_trace(str(brief.project.id)),
            timeout_seconds=SCENE_TIMEOUT_SECONDS,
        )
    )


async def write_scene(brief: SceneBrief) -> CoverScene | None:
    """One scene in the carousel's language, or None when none is usable."""
    english = brief.project.language.casefold().startswith(IdeaLocale.EN.value)
    return await scene_service(brief).scene(
        CoverIdeasRequest(
            topic=brief.topic,
            palette=None,
            locale=IdeaLocale.EN if english else IdeaLocale.PT,
            user_id=brief.project.owner_id or "",
        ),
        brief.rules,
    )


async def _written(
    run: CoverGenerationRun, project: CarouselProject
) -> CoverScene | None:
    """Read the history, write the scene with no session open, then keep it."""
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.modules.editorial.infrastructure.cover_history import CoverHistory

    async with get_session_maker()() as session:
        history = CoverHistory(session)
        rules = SceneRules(
            latest=await history.latest_scenes(project),
            owner_name=await history.owner_name(project.owner_id or ""),
        )
    scene = await write_scene(
        SceneBrief(project=project, topic=run.prompt, rules=rules)
    )
    if scene is not None:
        async with get_session_maker()() as session:
            await CoverHistory(session).record_scene(run.generation.id, scene)
    return scene


async def scened_cover(
    wiring: CoverRunWiring, run: CoverGenerationRun, project: CarouselProject
) -> tuple[CoverRunWiring, CoverGenerationRun]:
    """``wiring`` and ``run`` with the written scene, or unchanged without one."""
    from rag_backend.agents.cover_generation_prompts import cover_scene_edit_prompt

    log = logger.bind(project_id=str(project.id), generation_id=str(run.generation.id))
    try:
        scene = await _written(run, project)
    except Exception as exc:
        log.warning(
            LOG_COVER_SCENE, outcome=LOG_COVER_SCENE_FAILED, error=type(exc).__name__
        )
        return wiring, run
    if scene is None:
        log.info(LOG_COVER_SCENE, outcome=LOG_COVER_SCENE_FALLBACK)
        return wiring, run
    direction = scene.direction()
    generation = replace(run.generation, prompt_sha256=prompt_digest(direction))
    log.info(LOG_COVER_SCENE, outcome=LOG_COVER_SCENE_WRITTEN)
    return (
        replace(wiring, render_prompt=cover_scene_edit_prompt),
        replace(run, generation=generation, prompt=direction),
    )


def scened_cover_task(
    wiring: CoverRunWiring, run: CoverGenerationRun, project: CarouselProject
) -> Callable[[], Awaitable[CoverGenerationStatus]]:
    """The scene, then the run and the slide-1 selection.

    The selection compares slide 1 with ``project`` as it is now, at scheduling,
    not as it is once the scene is written.
    """
    scheduled = replace(project)

    async def _execute() -> CoverGenerationStatus:
        chosen_wiring, chosen_run = await scened_cover(wiring, run, scheduled)
        return await selecting_cover_task(chosen_wiring, chosen_run, scheduled)()

    return _execute


__all__ = ["SceneBrief", "scened_cover", "scened_cover_task", "write_scene"]
