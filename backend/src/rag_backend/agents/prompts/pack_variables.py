"""The values a strict prompt receives, one model per capability.

A blank required value is refused like a missing one. Optional values are
always present, so a strict template may test them without a default.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError

from rag_backend.agents.prompts.pack_errors import PromptVariablesError
from rag_backend.domain.constants.prompt_packs import PromptCapability

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
SlideToken = Annotated[str, StringConstraints(pattern=r"\A[A-Za-z0-9_-]{0,40}\z")]


class PromptVariables(BaseModel):
    """Base of the variable models; the profile's voice reaches every prompt."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    profile_name: str = ""
    forbidden_phrases: tuple[str, ...] = ()
    speaks_as_person: bool = False


class HookVariables(PromptVariables):
    """Slide-1 hook candidates."""

    topic: RequiredText
    audience: RequiredText
    brief: str = ""
    sources: str = ""


class OutlineVariables(HookVariables):
    """The slide plan."""

    roles: tuple[str, ...]
    slide_count: int
    locale: RequiredText
    phase: RequiredText
    presentation_policy_context: RequiredText
    persona_context: str = ""
    revision_notes: str = ""
    objects: tuple[str, ...] = ()


class ContentVariables(PromptVariables):
    """One slide's copy."""

    slide_number: int
    title: RequiredText
    key_points: str = ""
    role: RequiredText
    hook_text: str = ""
    locale: RequiredText
    phase: RequiredText
    presentation_policy_context: RequiredText
    persona_context: RequiredText
    quality_rubric: RequiredText
    slide_limits: str = ""
    source_passage: str = ""


class CaptionVariables(PromptVariables):
    """The post caption."""

    title: RequiredText
    slide_headings: tuple[tuple[int, str], ...]
    slide_texts: tuple[str, ...] = ()
    cta_goal: RequiredText
    cta_sentence: str = ""


class TranslationVariables(PromptVariables):
    """The English version of the slides."""

    slides_json: RequiredText
    quality_rubric: RequiredText


class PersonaEnforceVariables(PromptVariables):
    """The company's voice guide: the profile's style and its own sample texts."""

    tone_formal: float
    tone_conversational: float
    tone_humorous: float
    sentence_structure: RequiredText
    paragraph_style: RequiredText
    opinion_expression: RequiredText
    expertise_areas: tuple[str, ...]
    preferred_phrases: tuple[str, ...]
    writing_samples: tuple[str, ...]


class PersonaEvaluateVariables(PromptVariables):
    """The voice score of one slide."""

    style_guide: RequiredText
    content: RequiredText


class SlideFixVariables(PromptVariables):
    """One failing slide to rewrite; ``only_voice`` when nothing else holds it."""

    slide_index: int
    slide_type: SlideToken = ""
    role: SlideToken = ""
    slide_json: RequiredText
    source: str = ""
    issues: tuple[str, ...]
    only_voice: bool = False
    style_guide: str = ""
    heading_max_characters: int
    body_max_characters: int
    voice_floor: int
    quality_rubric: RequiredText


class VoiceRewriteVariables(PromptVariables):
    """The texts of a slide that does not sound like its persona yet."""

    style_guide: RequiredText
    title: RequiredText
    facts: tuple[str, ...]
    slide_json: RequiredText
    slide_limits: str = ""
    notes: tuple[str, ...] = ()
    tried: str = ""
    lost: tuple[str, ...] = ()
    added: tuple[str, ...] = ()
    excess: tuple[str, ...] = ()


VARIABLES: Mapping[PromptCapability, type[PromptVariables]] = {
    PromptCapability.HOOK: HookVariables,
    PromptCapability.OUTLINE: OutlineVariables,
    PromptCapability.CONTENT: ContentVariables,
    PromptCapability.CAPTION: CaptionVariables,
    PromptCapability.TRANSLATION: TranslationVariables,
    PromptCapability.PERSONA_ENFORCE: PersonaEnforceVariables,
    PromptCapability.PERSONA_EVALUATE: PersonaEvaluateVariables,
    PromptCapability.SLIDE_FIX: SlideFixVariables,
    PromptCapability.VOICE_REWRITE: VoiceRewriteVariables,
}


def checked_variables(
    capability: PromptCapability, values: Mapping[str, object]
) -> dict[str, object]:
    """``values`` validated for ``capability``; raises ``PromptVariablesError``."""
    model = VARIABLES[capability]
    try:
        checked = model.model_validate(values)
    except ValidationError as exc:
        names = dict.fromkeys(str(error["loc"][0]) for error in exc.errors())
        raise PromptVariablesError(capability.value, tuple(names)) from exc
    return {name: getattr(checked, name) for name in model.model_fields}


__all__ = ["VARIABLES", "PromptVariables", "checked_variables"]
