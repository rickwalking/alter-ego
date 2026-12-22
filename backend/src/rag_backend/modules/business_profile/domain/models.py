"""``BusinessProfile``: who a carousel speaks for, as validated immutable data.

A profile only selects parts that exist in code (modes, a prompt pack, a visual
template, gates). It holds no prompt, template, CSS or secret. A value it does not
declare stays ``None``; nothing falls back to another profile.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from rag_backend.modules.business_profile.domain.values import (
    AssetName,
    CtaSentence,
    Handle,
    HexColor,
    HostName,
    HttpsUrl,
    Locale,
    ProfileKey,
    Text,
)

_ERR_DEFAULT_MODE = "default_mode must be one of modes"

Ratio = Annotated[float, Field(ge=0, le=1)]


class ProfileStatus(StrEnum):
    """``draft`` may reference parts not built yet; the others may not."""

    DRAFT = "draft"
    BETA = "beta"
    ACTIVE = "active"


class VoiceMode(StrEnum):
    """A person speaking for themselves, or a company."""

    PERSONAL = "personal"
    INSTITUTIONAL = "institutional"


class _ProfilePart(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ProfileIdentity(_ProfilePart):
    """What the slides show about the author."""

    voice_mode: VoiceMode
    persona_name: Text
    creator_name: Text
    handle: Handle
    website: HostName | None = None
    avatar_asset: AssetName | None = None
    broker_registration: Text | None = None


class ProfileTone(_ProfilePart):
    """Persona tone, each from 0 to 1."""

    formal: Ratio
    conversational: Ratio
    humorous: Ratio


class ProfilePersona(_ProfilePart):
    """Seed of the profile's persona."""

    tone_attributes: ProfileTone
    sentence_structure_preferences: Text
    paragraph_style: Text
    opinion_expression: Text
    expertise_areas: tuple[Text, ...] = ()
    preferred_phrases: tuple[Text, ...] = ()
    forbidden_phrases: tuple[Text, ...] = ()


class CtaSentences(_ProfilePart):
    """The last slide's sentence for each goal."""

    follow: CtaSentence
    send: CtaSentence
    comment: CtaSentence


class LocalizedCta(_ProfilePart):
    """CTA sentences per language."""

    pt: CtaSentences
    en: CtaSentences


class ProfileEditorial(_ProfilePart):
    """What the profile may publish and which prompts write it."""

    modes: tuple[Text, ...] = Field(min_length=1)
    default_mode: Text
    prompt_pack: Text
    audience: Text | None = None
    topics: tuple[Text, ...] = ()
    cta: LocalizedCta

    @model_validator(mode="after")
    def _default_mode_is_offered(self) -> Self:
        if self.default_mode not in self.modes:
            raise ValueError(_ERR_DEFAULT_MODE)
        return self


class SeedSource(_ProfilePart):
    """A source every new carousel of the profile may cite."""

    title: Text
    url: HttpsUrl


class ProfileSources(_ProfilePart):
    """Where factual claims may come from."""

    require_citation_per_claim: bool = False
    allowed_domains: tuple[HostName, ...] = ()
    seed: tuple[SeedSource, ...] = ()


class ProfileFonts(_ProfilePart):
    """Type family of the slides and of handwritten labels."""

    type: Text
    hand: Text


class ProfileVisual(_ProfilePart):
    """The slide template and its brand colors."""

    template: Text
    theme: Text | None = None
    palette: dict[str, HexColor] = Field(default_factory=dict)
    shades: dict[str, HexColor] = Field(default_factory=dict)
    fonts: ProfileFonts | None = None


class LocalizedText(_ProfilePart):
    """One text per language."""

    pt: Text
    en: Text


class ProfileGates(_ProfilePart):
    """Checks a carousel must pass before approval."""

    slop: Text
    compliance: Text
    footer_disclaimer: LocalizedText | None = None


class ProfilePublication(_ProfilePart):
    """Whether this profile may publish."""

    enabled: bool


class BusinessProfile(_ProfilePart):
    """One company's (or person's) editorial configuration."""

    schema_version: Literal[1]
    key: ProfileKey
    display_name: Text
    status: ProfileStatus
    identity: ProfileIdentity
    locales: tuple[Locale, ...] = Field(min_length=1)
    persona: ProfilePersona | None = None
    editorial: ProfileEditorial
    sources: ProfileSources = Field(default_factory=ProfileSources)
    visual: ProfileVisual
    gates: ProfileGates
    publication: ProfilePublication


__all__ = [
    "BusinessProfile",
    "CtaSentences",
    "LocalizedCta",
    "LocalizedText",
    "ProfileEditorial",
    "ProfileFonts",
    "ProfileGates",
    "ProfileIdentity",
    "ProfilePersona",
    "ProfilePublication",
    "ProfileSources",
    "ProfileStatus",
    "ProfileTone",
    "ProfileVisual",
    "SeedSource",
    "VoiceMode",
]
