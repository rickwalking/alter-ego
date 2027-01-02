"""Which prompt pack and content mode a carousel's prompts come from."""

from __future__ import annotations

from dataclasses import dataclass, field

from rag_backend.domain.constants.content_mode import (
    CONTENT_MODE_CURIOSITIES,
    CONTENT_MODE_EDUCATIONAL,
    CONTENT_MODE_POV,
    CONTENT_MODE_STORY,
    DEFAULT_CONTENT_MODE,
)
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_AUTHOR,
    PROMPT_PACK_BUSINESS_V6,
    PROMPT_PACK_LEGACY,
    PROMPT_PACK_PERSONAL_V1,
    PROMPT_PACK_STUDIO_V1,
    PROMPT_PACK_STUDIO_V2,
    PROMPT_PACK_STUDIO_V3,
)
from rag_backend.domain.models.team_notes import NO_NOTES, TeamNotes

_ADDED_PERSONAL_MODES = frozenset({
    CONTENT_MODE_EDUCATIONAL,
    CONTENT_MODE_STORY,
    CONTENT_MODE_CURIOSITIES,
})

_PACKS_THAT_KEEP_RULES = frozenset({
    PROMPT_PACK_BUSINESS_V6,
    PROMPT_PACK_STUDIO_V2,
    PROMPT_PACK_STUDIO_V3,
})
_PACKS_THAT_SAY_AGAIN = _PACKS_THAT_KEEP_RULES | {
    PROMPT_PACK_PERSONAL_V1,
    PROMPT_PACK_STUDIO_V1,
}


@dataclass(frozen=True, kw_only=True)
class VoiceStyle:
    """How a company writes, as its business profile states it.

    Nothing has a default: a value the profile lacks must not come from somebody else.
    """

    tone_formal: float
    tone_conversational: float
    tone_humorous: float
    sentence_structure: str
    paragraph_style: str
    opinion_expression: str
    expertise_areas: tuple[str, ...]
    preferred_phrases: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class PackVoice:
    """Who signs the carousel, how and what they never say, for a pack's prompts.

    ``profile_name`` is the persona's; ``signer`` is the name to write when the persona
    has one that only the server uses.
    """

    profile_name: str
    forbidden_phrases: tuple[str, ...] = ()
    style: VoiceStyle | None = None
    signer: str = ""
    speaks_as_person: bool = False


@dataclass(frozen=True, kw_only=True)
class PromptScope:
    """The carousel's pack and voice (from its business profile) and content mode.

    The legacy pack has no ``voice``: its prompts name their author themselves.
    ``draws_objects`` is true when the slide template draws from the object library.
    ``notes`` is how the studio asked its team to work. ``other_author`` is true when a
    persona that is not the studio's own signs the carousel.
    """

    pack: str = PROMPT_PACK_LEGACY
    mode: str = DEFAULT_CONTENT_MODE
    voice: PackVoice | None = None
    draws_objects: bool = False
    notes: TeamNotes = NO_NOTES
    other_author: bool = False

    @property
    def prompt_files(self) -> str:
        """The pack whose files are read.

        The personal files name their author's trade, so another author has its own.
        The files of the modes added later name no trade: every author shares them.
        """
        if self.mode_pack != self.pack:
            return self.mode_pack
        if self.other_author and self.pack == PROMPT_PACK_LEGACY:
            return PROMPT_PACK_AUTHOR
        return self.pack

    @property
    def mode_pack(self) -> str:
        """The pack that holds the mode's texts.

        A released pack never changes, so the modes the personal studio gained later
        have a pack of their own. ``pack`` stays the personal one: who signs, whose
        voice it is and what else the carousel gets are the same.
        """
        if self.pack == PROMPT_PACK_LEGACY and self.mode in _ADDED_PERSONAL_MODES:
            return PROMPT_PACK_PERSONAL_V1
        return self.pack

    @property
    def says_low_slides_again(self) -> bool:
        """Whether a slide under the voice limit is said again before a review."""
        return self.mode_pack in _PACKS_THAT_SAY_AGAIN

    @property
    def keeps_rules(self) -> bool:
        """Whether a slide told again for its voice must keep its facts and rules."""
        return self.mode_pack in _PACKS_THAT_KEEP_RULES

    def speaks_as(self, persona_name: str) -> bool:
        """Whether that persona's texts and corrections belong in these prompts.

        The personal pack takes any persona; a company pack only its own.
        """
        if self.pack == PROMPT_PACK_LEGACY:
            return True
        return self.voice is not None and self.voice.profile_name == persona_name


@dataclass(frozen=True)
class RenderedPrompt:
    """A prompt ready to send, its model settings and where it came from."""

    text: str
    model: dict[str, object] = field(default_factory=dict)
    trace: dict[str, str] = field(default_factory=dict)


LEGACY_SCOPE = PromptScope()
LEGACY_POV_SCOPE = PromptScope(mode=CONTENT_MODE_POV)

__all__ = [
    "LEGACY_POV_SCOPE",
    "LEGACY_SCOPE",
    "PackVoice",
    "PromptScope",
    "RenderedPrompt",
    "VoiceStyle",
]
