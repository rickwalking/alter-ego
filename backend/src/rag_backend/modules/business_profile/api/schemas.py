"""Response of the business profile endpoint."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel

from rag_backend.modules.business_profile.constants import GATE_BLOCKING
from rag_backend.modules.business_profile.domain.models import (
    BusinessProfile,
    ProfileStatus,
    VoiceMode,
)
from rag_backend.modules.business_profile.domain.studio_keys import is_studio_key


def _shown_name(profile: BusinessProfile) -> str:
    """Who speaks; the persona of a studio company has a name only the server uses."""
    identity = profile.identity
    is_studio = is_studio_key(profile.key)
    return identity.creator_name if is_studio else identity.persona_name


class BusinessProfileResponse(BaseModel):
    """What the studio needs to know about the deployment's profile."""

    key: str
    display_name: str
    status: ProfileStatus
    modes: list[str]
    default_mode: str
    voice_mode: VoiceMode
    persona_name: str
    audience: str | None
    source_domains: list[str]
    citation_required: bool
    compliance: str
    blocks_slop: bool
    template: str
    fonts: list[str]
    publication_enabled: bool

    @classmethod
    def of(cls, profile: BusinessProfile, *, publishes: bool) -> Self:
        """The public part of a profile: no prompt, phrase list or approval.

        ``publishes`` says whether the deployment may publish for the profile.
        """
        fonts = profile.visual.fonts
        return cls(
            key=profile.key,
            display_name=profile.display_name,
            status=profile.status,
            modes=list(profile.editorial.modes),
            default_mode=profile.editorial.default_mode,
            voice_mode=profile.identity.voice_mode,
            persona_name=_shown_name(profile),
            audience=profile.editorial.audience,
            source_domains=list(profile.sources.allowed_domains),
            citation_required=profile.sources.require_citation_per_claim,
            compliance=profile.gates.compliance,
            blocks_slop=profile.gates.slop == GATE_BLOCKING,
            template=profile.visual.template,
            fonts=[] if fonts is None else [fonts.type, fonts.hand],
            publication_enabled=publishes and profile.publication.enabled,
        )


__all__ = ["BusinessProfileResponse"]
