"""Outline generation by content mode (ADR-0021).

- No brief or a fixed contract (v1-v3): the legacy outline, unchanged.
- Radar IA v4: the outline sized to the project's deck, roles stamped by
  position from the contract.
- Educational: the same, with each citation checked against the given sources.
- "Ponto de Vista": the ``carousel_pov/v1`` outline from the owner's thesis,
  roles stamped by position, five hook candidates on slide 1 and the
  "thesis on slides 1-2" outline check.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_normalize import (
    OUTLINE_FIELD_KEY_POINTS,
    OUTLINE_FIELD_TITLE,
    normalize_editorial_outline,
    stamp_outline_roles,
)
from rag_backend.application.services.carousel.pov_checks import thesis_appears_early
from rag_backend.application.services.carousel.presentation_policy import (
    render_presentation_policy_context,
)
from rag_backend.application.services.carousel.recent_hooks import drop_reused_openings
from rag_backend.domain.citations import (
    ERR_SOURCES_REQUIRED,
    citable_ids,
    keep_known_citations,
    numbered_sources,
    without_repeated_cover_source,
)
from rag_backend.domain.company_documents import official_texts
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.content_mode import CONTENT_MODE_CURIOSITIES
from rag_backend.domain.constants.pov_prompts import (
    OUTLINE_CHECK_THESIS_EARLY,
    OUTLINE_FIELD_HOOK_CANDIDATES,
    OUTLINE_FIELD_OUTLINE_CHECKS,
)
from rag_backend.domain.constants.presentation_roles import (
    VIOLATION_CITATION_MISSING,
)
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_LEGACY,
    PROMPT_PACK_PERSONAL_V1,
    PROMPT_PACK_STUDIO_V1,
    PROMPT_PACK_STUDIO_V2,
    PROMPT_PACK_STUDIO_V3,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_OUTLINE
from rag_backend.domain.models.outline_revision import (
    OutlineRevision,
    OutlineRevisionRequest,
)
from rag_backend.domain.models.pov_prompts import (
    PovHookRequest,
    PovOutlineRequest,
    PovThesis,
    RadarHookRequest,
    SizedOutlineRequest,
    SlidePolicyContext,
)
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.post_sites import shares_posts
from rag_backend.domain.run_work import WORK_PLANNING, RunWork, site_of, tell_work
from rag_backend.domain.source_reference import labelled_texts
from rag_backend.domain.source_standing import RIVAL_ORIGIN, is_rival

logger = structlog.get_logger(__name__)

LOG_HOOK_CANDIDATES_FAILED = "pov_hook_candidates_failed"
_EARLY_SLIDES = 2
_ORIGIN = "Origem: {} | {}\n{}"
_LAST_CHOICE = "só se nenhuma outra fonte disser"
_LAST_RESORT = "(vídeo ou rede social: último recurso)"


class OutlineAgent(Protocol):
    """The outline agent's calls used here (structural: no application->agents import)."""

    async def generate_outline_for(
        self, request: SizedOutlineRequest
    ) -> list[dict[str, object]]: ...

    async def generate_pov_outline(
        self, request: PovOutlineRequest
    ) -> list[dict[str, object]]: ...

    async def hook_candidates(self, request: PovHookRequest) -> list[str]: ...

    async def radar_hook_candidates(self, request: RadarHookRequest) -> list[str]: ...

    async def revise_outline(
        self, request: OutlineRevisionRequest
    ) -> OutlineRevision: ...


@dataclass(frozen=True)
class ModeOutlineRequest:
    """The workflow brief plus the project's content-mode brief.

    ``recent_hooks`` are the owner's recent slide-1 openings (forbidden reuses
    on the POV hook prompt) and ``hook_seed`` rotates the chosen hook across
    the candidates, so consecutive carousels stop repeating an opening.
    ``checks_claims``: each cited article must be in one of the sources.
    """

    workflow_input: EditorialWorkflowStartInput
    brief: ContentModeBrief | None = None
    recent_hooks: tuple[str, ...] = ()
    hook_seed: int = 0
    checks_claims: bool = False

    @property
    def cites_sources(self) -> bool:
        """True when slides name their sources.

        The contract makes a rule do it. A profile asks it of a news item, where there
        is a source to name.
        """
        wanted = self.brief is not None and self.brief.names_sources
        return self.must_cite or (wanted and bool(self.citable()))

    def citable(self) -> tuple[str, ...]:
        """The ids of the sources with a text that can support a fact."""
        return citable_ids(self.citable_texts())

    @property
    def must_cite(self) -> bool:
        """True when the contract makes a rule name its source."""
        return (
            self.brief is not None
            and VIOLATION_CITATION_MISSING in self.brief.policy.rule_severities
        )

    def citable_texts(self) -> list[str]:
        """The texts a slide may cite, each in its place.

        Where claims are checked, a document of the company itself is none of them.
        """
        sources = self.workflow_input.sources
        if self.checks_claims:
            return official_texts(sources)
        return [source.get("content", "") for source in sources]

    def source_texts(self) -> list[str]:
        """The source documents' text, under their ids when slides must cite them.

        Otherwise each text says which page it is from, or that it is the author's. A
        mode that weighs its sources reads the origin of each one in its own form.
        """
        sources = self.workflow_input.sources
        named = self.brief is not None and _names_origins(self.brief.prompts)
        texts = [with_origin(s) if named else s.get("content", "") for s in sources]
        if not named and not self.must_cite:
            texts = labelled_texts(sources, LANGUAGE_PT)
        return numbered_sources(texts) if self.cites_sources else texts


def _names_origins(scope: PromptScope) -> bool:
    """Whether the mode's prompt weighs one source against another.

    The prompts written before that keep the sources as they always got them.
    """
    return scope.mode == CONTENT_MODE_CURIOSITIES or scope.mode_pack in {
        PROMPT_PACK_PERSONAL_V1,
        PROMPT_PACK_STUDIO_V1,
        PROMPT_PACK_STUDIO_V2,
        PROMPT_PACK_STUDIO_V3,
    }


def with_origin(source: Mapping[str, str]) -> str:
    """The text of a source after the page and the site it was read on."""
    text, site = source.get("content", ""), site_of(source.get("url", ""))
    if not text or site is None:
        return text
    if is_rival(source):
        return _ORIGIN.format(RIVAL_ORIGIN, _LAST_CHOICE, text)
    where = f"{site} {_LAST_RESORT}" if shares_posts(site) else site
    return _ORIGIN.format(source.get("title", "").strip() or site, where, text)


def known_sources(request: ModeOutlineRequest) -> tuple[str, ...]:
    """The ids the outline may cite; raises when it must cite and has no source."""
    if not request.cites_sources:
        return ()
    ids = request.citable()
    if not ids:
        raise ValueError(ERR_SOURCES_REQUIRED)
    return ids


async def ensure_citable_sources(
    db: AsyncSession | None,
    project_id: str,
    workflow_input: EditorialWorkflowStartInput,
) -> None:
    """Refuse a start whose contract cites sources when there is none to cite.

    Nothing adds a source after the start, so the outline could never be written.
    """
    brief = await load_content_mode_brief(db, project_id)
    known_sources(ModeOutlineRequest(workflow_input=workflow_input, brief=brief))


def _sizing(
    brief: ContentModeBrief, request: ModeOutlineRequest, known: tuple[str, ...]
) -> SlidePolicyContext:
    checked = request.citable_texts() if request.checks_claims else []
    return SlidePolicyContext(
        policy_version=brief.policy.version,
        slide_count=brief.policy.slide_count,
        policy_context=render_presentation_policy_context(brief.policy),
        roles=tuple(slide.role or "" for slide in brief.policy.slides),
        prompts=brief.prompts,
        known_sources=known,
        checked_sources=tuple(checked),
    )


def _thesis(brief: ContentModeBrief) -> PovThesis:
    return PovThesis(
        thesis=brief.thesis,
        personal_proof=brief.personal_proof,
        pov_format=brief.pov_format,
        prompts=brief.prompts,
        quotes=brief.quotes,
    )


def _slide_text(slide: dict[str, object]) -> str:
    points = slide.get(OUTLINE_FIELD_KEY_POINTS)
    joined = " ".join(str(p) for p in points) if isinstance(points, list) else ""
    return f"{slide.get(OUTLINE_FIELD_TITLE, '')} {joined}"


async def _hooks(
    agent: OutlineAgent, request: ModeOutlineRequest, brief: ContentModeBrief
) -> list[str]:
    """Hook candidates; a failure keeps the outline (the owner can type one).

    POV hooks argue the owner's thesis; Radar IA v4 hooks come from
    the brief and the sources only.
    """
    workflow_input = request.workflow_input
    try:
        if not brief.is_pov:
            return await agent.radar_hook_candidates(
                RadarHookRequest(
                    topic=workflow_input.topic,
                    audience=workflow_input.audience,
                    brief=workflow_input.brief,
                    sources=request.source_texts(),
                    prompts=brief.prompts,
                )
            )
        return await agent.hook_candidates(
            PovHookRequest(
                topic=workflow_input.topic,
                audience=workflow_input.audience,
                pov=_thesis(brief),
                recent_hooks=request.recent_hooks,
            )
        )
    except (ValueError, TypeError):
        logger.warning(LOG_HOOK_CANDIDATES_FAILED)
        return []


async def _selection(
    agent: OutlineAgent, request: ModeOutlineRequest, brief: ContentModeBrief
) -> HookSelection:
    """The hook candidates minus reused recent openings, plus the seed."""
    hooks = await _hooks(agent, request, brief)
    return HookSelection(
        candidates=drop_reused_openings(hooks, request.recent_hooks),
        seed=request.hook_seed,
    )


@dataclass(frozen=True)
class HookSelection:
    """The hook candidates and the rotation seed of one outline.

    Without a saved hook the chosen one is ``candidates[seed % len]``: the seed
    (the owner's slide-1 hook count) grows by one per carousel, so consecutive
    carousels never pick the same candidate.
    """

    candidates: list[str]
    seed: int = 0


def attach_hook_and_checks(
    outline: list[dict[str, object]],
    brief: ContentModeBrief,
    selection: HookSelection,
) -> list[dict[str, object]]:
    """Slide 1 carries the candidates, the chosen hook and the outline checks."""
    if not outline:
        return outline
    hooks = selection.candidates
    first = dict(outline[0])
    first[OUTLINE_FIELD_HOOK_CANDIDATES] = hooks
    chosen = brief.hook_text or (hooks[selection.seed % len(hooks)] if hooks else "")
    if chosen:
        first[OUTLINE_FIELD_TITLE] = chosen
    early = [_slide_text(slide) for slide in [first, *outline[1:_EARLY_SLIDES]]]
    first[OUTLINE_FIELD_OUTLINE_CHECKS] = {
        OUTLINE_CHECK_THESIS_EARLY: thesis_appears_early(early, brief.thesis),
    }
    return [first, *outline[1:]]


def picked_hook_updates(
    brief: ContentModeBrief | None, outline: list[dict[str, object]]
) -> dict[str, object]:
    """The saved outline with the opening the owner picked during its review."""
    if brief is None or not brief.has_roles or not brief.hook_text or not outline:
        return {}
    if outline[0].get(OUTLINE_FIELD_TITLE) == brief.hook_text:
        return {}
    first = {**outline[0], OUTLINE_FIELD_TITLE: brief.hook_text}
    return {STATE_FIELD_OUTLINE: [first, *outline[1:]]}


async def _pov_outline(
    agent: OutlineAgent, request: ModeOutlineRequest, brief: ContentModeBrief
) -> list[dict[str, object]]:
    raw = await agent.generate_pov_outline(
        PovOutlineRequest(
            topic=request.workflow_input.topic,
            audience=request.workflow_input.audience,
            brief=request.workflow_input.brief,
            sources=request.source_texts(),
            pov=_thesis(brief),
            roles=tuple(slide.role or "" for slide in brief.policy.slides),
            policy_context=render_presentation_policy_context(brief.policy),
            persona=request.workflow_input.persona,
        )
    )
    outline = normalize_editorial_outline(stamp_outline_roles(raw, brief.policy))
    return attach_hook_and_checks(
        outline, brief, await _selection(agent, request, brief)
    )


async def generate_outline_for_mode(
    agent: OutlineAgent, request: ModeOutlineRequest
) -> list[dict[str, object]]:
    """The outline for the project's mode (legacy when there is no role contract)."""
    await tell_work(RunWork(WORK_PLANNING))
    brief = request.brief
    workflow_input = request.workflow_input
    if brief is not None and brief.is_pov:
        return await _pov_outline(agent, request, brief)
    known = known_sources(request)
    sizing = _sizing(brief, request, known) if brief and brief.has_roles else None
    outline = await agent.generate_outline_for(
        SizedOutlineRequest(
            topic=workflow_input.topic,
            audience=workflow_input.audience,
            brief=workflow_input.brief,
            sources=request.source_texts(),
            sizing=sizing,
            prompts=prompts_of(brief),
        )
    )
    if brief is None or sizing is None:
        return outline
    if known:
        outline = keep_known_citations(outline, known)
    if not request.checks_claims and brief.prompts.pack != PROMPT_PACK_LEGACY:
        outline = without_repeated_cover_source(outline)
    stamped = normalize_editorial_outline(stamp_outline_roles(outline, brief.policy))
    return attach_hook_and_checks(
        stamped, brief, await _selection(agent, request, brief)
    )


__all__ = [
    "HookSelection",
    "ModeOutlineRequest",
    "OutlineAgent",
    "attach_hook_and_checks",
    "ensure_citable_sources",
    "generate_outline_for_mode",
    "picked_hook_updates",
    "with_origin",
]
