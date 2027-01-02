"""``BusinessProfile``: who a carousel speaks for, as validated immutable data.

A profile only selects parts that exist in code (modes, a prompt pack, a visual
template, gates). It holds no prompt, template, CSS or secret. A value it does not
declare stays ``None``; nothing falls back to another profile.

``StarterKit`` is what a new deployment of a profile starts with, and who approved it.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from rag_backend.domain.models.slide_look import PhotoCredit, PictureName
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
_WEIGHTS_TOTAL = 1.0
_WEIGHTS_TOLERANCE = 0.001
_MIN_SAMPLES = 3
_MIN_TOPICS = 8
_MAX_AUDIENCE = 500
_ERR_WEIGHTS = "the criteria weights must add up to 1"
_ERR_CRITERION_IDS = "each criterion needs its own id"

Audience = Annotated[Text, Field(max_length=_MAX_AUDIENCE)]
Ratio = Annotated[float, Field(ge=0, le=1)]
Share = Annotated[float, Field(gt=0, le=1)]
ReviewHash = Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]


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
    handle: Handle | None = None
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
    audience: Audience | None = None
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


def _unsaid(value: object) -> bool:
    return value is None


class ProfileSources(_ProfilePart):
    """Where factual claims may come from.

    ``documents`` is set for one carousel, when its person wants it written without the
    documents of the company, and left out of the stored profile of every other.
    """

    require_citation_per_claim: bool = False
    allowed_domains: tuple[HostName, ...] = ()
    seed: tuple[SeedSource, ...] = ()
    documents: Literal["unused"] | None = Field(default=None, exclude_if=_unsaid)


class ProfileFonts(_ProfilePart):
    """Type family of the slides and of handwritten labels."""

    type: Text
    hand: Text


class CoverPhoto(_ProfilePart):
    """The photo a person chose for slide 1; ``credit`` when it is one of others."""

    picture: PictureName
    credit: PhotoCredit | None = Field(default=None, exclude_if=_unsaid)


class ProfileVisual(_ProfilePart):
    """The slide template and its brand colors.

    ``pictures`` says that a template which draws its own objects shows generated
    pictures in their place, and ``cover`` is the photo slide 1 starts with. Both are
    chosen for one carousel, and left out of the stored profile of every other.
    ``edition`` is how the designs drew a company when its carousel was made. One made
    before there was a second edition has none, and keeps the look it has.
    """

    template: Text
    theme: Text | None = None
    palette: dict[str, HexColor] = Field(default_factory=dict)
    shades: dict[str, HexColor] = Field(default_factory=dict)
    fonts: ProfileFonts | None = None
    pictures: Literal["generated"] | None = Field(default=None, exclude_if=_unsaid)
    cover: CoverPhoto | None = Field(default=None, exclude_if=_unsaid)
    edition: Literal[2] | None = Field(default=None, exclude_if=_unsaid)


class LocalizedText(_ProfilePart):
    """One text per language."""

    pt: Text
    en: Text


class InsuranceAnswer(StrEnum):
    """What a studio company without claim rules said about selling insurance."""

    UNANSWERED = "unanswered"
    NO = "no"
    NO_AGAIN = "no_again"


class InsurerApprover(_ProfilePart):
    """Who approves the company's texts at the insurer; what nobody stated is None."""

    insurer: Text | None = None
    name: Text | None = None
    role: Text | None = None


class ProfileGates(_ProfilePart):
    """Checks a carousel must pass before approval.

    ``insurance`` and ``approver`` are left out of the stored profile where unsaid.
    """

    slop: Text
    compliance: Text
    footer_disclaimer: LocalizedText | None = None
    insurance: InsuranceAnswer | None = Field(default=None, exclude_if=_unsaid)
    approver: InsurerApprover | None = Field(default=None, exclude_if=_unsaid)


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


class ApprovalState(StrEnum):
    """Whether the company approved the text as it is now."""

    MISSING = "missing"
    OUTDATED = "outdated"
    CURRENT = "current"


class StarterCriterion(_ProfilePart):
    """One thing the quality judge scores from 0 to 100."""

    id: Text
    name: Text
    description: Text
    guidance: Text
    weight: Share
    min_threshold: Share


class StarterRubric(_ProfilePart):
    """The quality rubric new carousels are scored with."""

    name: Text
    description: Text
    criteria: tuple[StarterCriterion, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _criteria_fit_together(self) -> Self:
        total = sum(each.weight for each in self.criteria)
        if abs(total - _WEIGHTS_TOTAL) > _WEIGHTS_TOLERANCE:
            raise ValueError(_ERR_WEIGHTS)
        if len({each.id for each in self.criteria}) != len(self.criteria):
            raise ValueError(_ERR_CRITERION_IDS)
        return self


class TopicPassage(_ProfilePart):
    """The part of a shipped source, and the articles in it, a topic relies on."""

    part: Text
    label: Text


class StarterTopic(_ProfilePart):
    """A subject to start with, the question it answers and its passages."""

    title: Text
    question: Text
    passages: tuple[TopicPassage, ...] = ()


class ReferenceSlide(_ProfilePart):
    """The wording of one slide of the reference deck, handwritten labels included."""

    title: Text
    body: Text | None = None
    points: tuple[Text, ...] = ()
    labels: tuple[Text, ...] = ()
    source: Text | None = None


class StarterApproval(_ProfilePart):
    """Who approved the review text, when, and exactly which text."""

    role: Text
    approved_on: date
    review_hash: ReviewHash


class StarterKit(_ProfilePart):
    """The persona samples, rubric and topics of one profile."""

    schema_version: Literal[1]
    profile_key: ProfileKey
    persona_description: Text
    writing_samples: tuple[Text, ...] = Field(min_length=_MIN_SAMPLES)
    rubric: StarterRubric
    topics: tuple[StarterTopic, ...] = Field(min_length=_MIN_TOPICS)
    reference_deck: tuple[ReferenceSlide, ...] = Field(min_length=1)
    approval: StarterApproval | None = None


__all__ = [
    "ApprovalState",
    "BusinessProfile",
    "CtaSentences",
    "InsuranceAnswer",
    "InsurerApprover",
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
    "ReferenceSlide",
    "SeedSource",
    "StarterApproval",
    "StarterCriterion",
    "StarterKit",
    "StarterRubric",
    "StarterTopic",
    "TopicPassage",
    "VoiceMode",
]
