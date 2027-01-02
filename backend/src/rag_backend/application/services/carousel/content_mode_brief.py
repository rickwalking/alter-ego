"""What the generators need to know about a project's content mode.

ADR-0021 D4: the mode is read from the project row at generation time, not
threaded through the LangGraph state, so manual, autopilot and resumed runs
see the same thesis. The POV inputs are create-only; ``hook_text`` is the
owner's pick at the outline gate.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    CarouselPresentationPolicy,
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel_template.identity import slide_identity
from rag_backend.application.services.carousel_template.prompts import project_prompts
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.content_mode import (
    CONTENT_MODE_NEWS_ANALYSIS,
    DEFAULT_CONTENT_MODE,
    DEFAULT_POV_FORMAT,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.content_mode import is_pov_family
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.news_quote import NewsQuote
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE, PromptScope
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.studio_team import carousel_notes

logger = structlog.get_logger(__name__)

LOG_BRIEF_UNAVAILABLE = "content_mode_brief_unavailable"


@dataclass(frozen=True, kw_only=True)
class ContentModeBrief:
    """A project's mode, its sized contract and the owner's POV inputs.

    cta_sentence is the last slide's sentence for its goal (PT);
    quotes are the scout-verified quotes of a pov_news project, news_sources the
    addresses of its topic;
    scope is the pack of the project's business profile, with its voice and how the
    studio asked its team to work;
    cited_sources are the texts a slide may cite, by id, when its claims are checked;
    names_sources tells that the profile wants the source of a news item on its slides.
    """

    content_mode: str
    policy: CarouselPresentationPolicy
    thesis: str = ""
    personal_proof: str = ""
    pov_format: str = DEFAULT_POV_FORMAT
    cta_goal: str | None = None
    hook_text: str = ""
    cta_sentence: str = ""
    quotes: tuple[NewsQuote, ...] = ()
    news_sources: tuple[str, ...] = ()
    scope: PromptScope = LEGACY_SCOPE
    cited_sources: Mapping[str, str] = field(default_factory=dict)
    names_sources: bool = False

    @property
    def is_pov(self) -> bool:
        """True for a POV-family project (``pov`` and ``pov_news``)."""
        return is_pov_family(self.content_mode)

    @property
    def prompts(self) -> PromptScope:
        """Where this project's prompts come from."""
        return replace(self.scope, mode=self.content_mode)

    @property
    def has_roles(self) -> bool:
        """True when the contract stamps roles (POV and Radar IA v4)."""
        return self.policy.has_roles

    def role_at(self, slide_index: int) -> str | None:
        """The role of a 1-based slide index in the sized contract."""
        for slide in self.policy.slides:
            if slide.slide_number == slide_index:
                return slide.role
        return None


def prompts_of(brief: ContentModeBrief | None) -> PromptScope:
    """The brief's prompts; the personal ones when there is no project to read."""
    return brief.prompts if brief else LEGACY_SCOPE


def _names_sources(project: CarouselProject) -> bool:
    """Whether a news carousel of this profile shows where its facts are from."""
    mode = project.content_mode or DEFAULT_CONTENT_MODE
    if mode != CONTENT_MODE_NEWS_ANALYSIS:
        return False
    return carousel_profile(project).sources.require_citation_per_claim


def brief_for_project(project: CarouselProject) -> ContentModeBrief:
    """Build the brief from a loaded project (sizes its contract)."""
    return ContentModeBrief(
        content_mode=project.content_mode or DEFAULT_CONTENT_MODE,
        policy=project_policy(project),
        thesis=project.pov_thesis or "",
        personal_proof=project.pov_personal_proof or "",
        pov_format=project.pov_format or DEFAULT_POV_FORMAT,
        cta_goal=project.cta_goal,
        hook_text=project.hook_text or "",
        cta_sentence=slide_identity(project).cta_sentence(
            project.cta_goal, LANGUAGE_PT
        ),
        quotes=project.pov_quotes,
        news_sources=project.pov_sources,
        scope=project_prompts(project),
        names_sources=_names_sources(project),
    )


async def load_content_mode_brief(
    db: AsyncSession | None, project_id: str
) -> ContentModeBrief | None:
    """The brief for ``project_id``; None without a session, project or contract.

    None keeps the generators on the legacy (fixed 7-slide) path, which is
    exactly today's behaviour for every project without a stamped contract. That
    path writes with the personal prompts, so a project of another pack raises.
    """
    if db is None or not project_id:
        return None
    project = await load_carousel_project(db, project_id)
    if project is None:
        return None
    try:
        brief = brief_for_project(project)
    except PresentationPolicyError:
        if project_prompts(project).pack != PROMPT_PACK_LEGACY:
            raise
        logger.warning(LOG_BRIEF_UNAVAILABLE, project_id=project_id)
        return None
    notes = await carousel_notes(db, project)
    return replace(brief, scope=replace(brief.scope, notes=notes))


__all__ = [
    "ContentModeBrief",
    "brief_for_project",
    "load_content_mode_brief",
    "prompts_of",
]
