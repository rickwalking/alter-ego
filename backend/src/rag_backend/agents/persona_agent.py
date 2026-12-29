"""Persona Agent for voice enforcement and style matching.

_ENFORCE_PROMPT_FALLBACK is a one-line fallback used when the prompt registry is
unavailable; the live prompt is agents/prompts/persona/v1/enforce.yaml.
"""

from dataclasses import asdict
from typing import cast

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage

from rag_backend.agents.constants import KEY_OVERALL
from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.prompts.registry import render_prompt, render_scoped_prompt
from rag_backend.agents.prompts.team_notes import with_note
from rag_backend.domain.constants.persona import (
    LOG_EVALUATE_PROMPT_FALLBACK,
    PERSONA_JUDGE_TEMPERATURE,
    PERSONA_SCORE_PART_KEYS,
    PERSONA_SCORE_TEN_POINT_MAX,
    PERSONA_SCORE_TEN_TO_HUNDRED,
)
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_LEGACY,
    PromptCapability,
)
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE, PromptScope
from rag_backend.domain.models.spoken_slide import SpokenSlide
from rag_backend.domain.persona_score import on_hundred_scale
from rag_backend.infrastructure.monitoring_langfuse import get_langfuse_runnable_config

logger = structlog.get_logger()

_ENFORCE_PROMPT_FALLBACK = (
    "Rewrite content to match this persona's voice. Prompt registry "
    "unavailable — load agents/prompts/persona/v1/enforce.yaml"
)


_EVALUATE_PROMPT_FALLBACK = (
    "Score the content below against the persona above on 0-100 and answer with JSON: "
    "tone_match, sentence_structure_match, opinion_strength, originality, "
    "human_authenticity, overall, suggestions."
)


_MAX_SAMPLES = 5
_UNSAID = "Sem preferência."


class PersonaAgent:
    """Enforces the persona's writing voice on all AI-generated content.

    ``prompts`` is the carousel's pack. The legacy pack keeps the personal guide and
    its fallbacks; another pack brings its own and a missing prompt raises. So do the
    modes the personal studio gained later, whose guide leaves the structure alone.
    """

    def __init__(
        self,
        persona: PersonaProfile,
        llm: BaseChatModel,
        prompts: PromptScope = LEGACY_SCOPE,
    ) -> None:
        self.persona = persona
        self.llm = llm
        self.prompts = prompts

    async def enforce(self, content: str, context: str = "") -> str:
        """Rewrite content to match the persona's voice.

        A blank text of a slide with points stays blank: its points say everything.
        """
        if self.prompts.mode_pack != PROMPT_PACK_LEGACY and not content.strip():
            return content
        content = sanitize_llm_input(content)
        context = sanitize_llm_input(context)

        style_guide = self.rewriting_guide(self.prompts, self._build_style_guide())
        prompt = (
            f"{style_guide}\n\nCONTEXT: {context}\n\nCONTENT TO REWRITE:\n{content}"
        )
        messages: list[BaseMessage] = [HumanMessage(content=prompt)]
        response = await self.llm.ainvoke(messages, get_langfuse_runnable_config())
        return cast(str, response.content)

    async def evaluate_match(self, content: str) -> dict[str, object]:
        """Score how well content matches the persona (0-100).

        The prompt (``persona/v1/evaluate.yaml``) names the 0-100 scale and asks
        for the voice only; the call asks for temperature 0 (the chat models default
        to 0.7, which moved an unchanged slide by 40+ points between two runs).
        Some reasoning models ignore the temperature; the content scoring reuses a
        slide's last score while its copy is unchanged, which is what keeps the gate
        stable.
        """
        content = sanitize_llm_input(content)
        messages: list[BaseMessage] = [
            HumanMessage(content=self._evaluate_prompt(content))
        ]
        response = await self.llm.ainvoke(
            messages,
            get_langfuse_runnable_config(),
            temperature=PERSONA_JUDGE_TEMPERATURE,
        )
        return self._parse_evaluation_response(cast(str, response.content))

    def _evaluate_prompt(self, content: str) -> str:
        variables: dict[str, object] = {
            "style_guide": self._build_style_guide(),
            "content": content,
        }
        if self.prompts.mode_pack != PROMPT_PACK_LEGACY:
            return render_scoped_prompt(
                self.prompts, PromptCapability.PERSONA_EVALUATE, variables
            ).text
        try:
            return render_prompt("persona", "evaluate", variables)[0]
        except Exception:
            logger.warning(LOG_EVALUATE_PROMPT_FALLBACK, exc_info=True)
            return f"{variables['style_guide']}\n\n{_EVALUATE_PROMPT_FALLBACK}\n\n{content}"

    def _parse_evaluation_response(self, response: str) -> dict[str, object]:
        """Parse the evaluation response into a structured dictionary.

        scores are on 0-100 (the voice gate's floor is 70). The prompt
        does not name the scale and the model often answers on 0-10 (prod
        2026-10-16: overall 8.2-8.9 for on-voice copy), which failed every POV
        voice gate. A response whose five scores are all at most 10 is read as
        a 0-10 answer and scaled to 0-100. ``overall`` is the gate's
        score, so an ``overall`` in (0, 10] is scaled on its own even when a
        sub-score is above 10 (prod: tone 78 with overall 7.8).
        """
        try:
            data = __import__("json").loads(response)
            scores = {field: float(data.get(field, 0)) for field in _SCORE_FIELDS}
        except Exception:
            return {**dict.fromkeys(_SCORE_FIELDS, 0.0), "suggestions": []}
        return {
            **_on_hundred_point_scale(scores),
            "suggestions": data.get("suggestions", []),
        }

    def style_guide(self) -> str:
        """The persona style guide (the slide prompt embeds it)."""
        return self._build_style_guide()

    async def say_again(self, slide: SpokenSlide) -> str:
        """The model's answer to one more try at the texts of ``slide``."""
        variables: dict[str, object] = {
            "style_guide": self._build_style_guide(),
            "title": slide.title,
            "facts": slide.facts,
            "slide_json": slide.texts_json,
            "slide_limits": slide.limits,
            "notes": slide.notes,
            "tried": slide.tried,
            "lost": slide.changes.lost,
            "added": slide.changes.added,
            "excess": slide.excess,
        }
        prompt = render_scoped_prompt(
            self.prompts, PromptCapability.VOICE_REWRITE, variables
        )
        messages: list[BaseMessage] = [HumanMessage(content=prompt.text)]
        response = await self.llm.ainvoke(messages, get_langfuse_runnable_config())
        return cast(str, response.content)

    @staticmethod
    def rewriting_guide(prompts: PromptScope, style_guide: str) -> str:
        """``style_guide`` for whoever rewrites a text, after the writer's note.

        The first draft follows the note, so a later rewrite must not undo it. The
        voice score reads the guide without it.
        """
        return with_note(prompts.notes.writing, style_guide)

    def _build_style_guide(self) -> str:
        """Build the style guide via the prompt registry.

        Output is byte-for-byte identical to the legacy inline f-string (proven
        by the golden-parity test); only the template now lives in
        agents/prompts/persona/v1/enforce.yaml.
        """
        if self.prompts.pack != PROMPT_PACK_LEGACY:
            return self.company_style_guide(self.prompts, self.persona)
        if self.prompts.mode_pack != PROMPT_PACK_LEGACY:
            return self.way_of_speaking(self.prompts, self.persona)
        forbidden = "\n".join(
            f"- {phrase}" for phrase in self.persona.forbidden_phrases
        )
        preferred = "\n".join(
            f"- {phrase}" for phrase in self.persona.preferred_phrases
        )
        samples = "\n".join(
            f"- {sample}" for sample in self.persona.writing_samples[:5]
        )
        variables: dict[str, object] = {
            "persona_name": self.persona.name,
            "tone_formal": self.persona.tone_attributes.get("formal", 0.5),
            "tone_conversational": self.persona.tone_attributes.get(
                "conversational", 0.5
            ),
            "tone_humorous": self.persona.tone_attributes.get("humorous", 0.5),
            "sentence_structure": self.persona.sentence_structure_preferences,
            "paragraph_style": self.persona.paragraph_style,
            "opinion_expression": self.persona.opinion_expression,
            "forbidden_phrases": forbidden if forbidden else "None",
            "preferred_phrases": preferred if preferred else "None",
            "expertise_areas": ", ".join(self.persona.expertise_areas),
            "writing_samples": samples if samples else "None",
        }
        try:
            return render_prompt("persona", "enforce", variables)[0]
        except Exception:
            return _ENFORCE_PROMPT_FALLBACK

    @staticmethod
    def way_of_speaking(prompts: PromptScope, persona: PersonaProfile) -> str:
        """How the persona sounds, for a mode that decides the structure itself."""
        tone = persona.tone_attributes
        variables: dict[str, object] = {
            "profile_name": persona.name,
            "forbidden_phrases": tuple(persona.forbidden_phrases),
            "tone_formal": tone.get("formal", 0.5),
            "tone_conversational": tone.get("conversational", 0.5),
            "tone_humorous": tone.get("humorous", 0.5),
            "sentence_structure": persona.sentence_structure_preferences.strip()
            or _UNSAID,
            "paragraph_style": persona.paragraph_style.strip() or _UNSAID,
            "opinion_expression": persona.opinion_expression.strip() or _UNSAID,
            "expertise_areas": tuple(persona.expertise_areas),
            "preferred_phrases": tuple(persona.preferred_phrases),
            "writing_samples": tuple(persona.writing_samples[:_MAX_SAMPLES]),
        }
        return render_scoped_prompt(
            prompts, PromptCapability.PERSONA_ENFORCE, variables
        ).text

    @staticmethod
    def company_style_guide(
        prompts: PromptScope, persona: PersonaProfile | None
    ) -> str:
        """How the company writes; a profile without a style raises.

        The stored persona only lends its sample texts, and only when it is the
        profile's own: another author's texts would bring that author's voice.
        """
        voice = prompts.voice
        variables: dict[str, object] = (
            dict(asdict(voice.style)) if voice is not None and voice.style else {}
        )
        own = persona is not None and prompts.speaks_as(persona.name)
        variables["writing_samples"] = (
            tuple(persona.writing_samples[:_MAX_SAMPLES]) if persona and own else ()
        )
        return render_scoped_prompt(
            prompts, PromptCapability.PERSONA_ENFORCE, variables
        ).text


__all__ = ["PersonaAgent"]


_SCORE_FIELDS = (*PERSONA_SCORE_PART_KEYS, KEY_OVERALL)


def _on_hundred_point_scale(scores: dict[str, float]) -> dict[str, float]:
    """Scores on 0-100; an all-at-most-10 answer is a 0-10 answer.

    The overall is scaled by itself, the sub-scores together.
    """
    values = scores.values()
    scaled = scores
    if not any(value > PERSONA_SCORE_TEN_POINT_MAX for value in values) and any(values):
        scaled = {
            field: value * PERSONA_SCORE_TEN_TO_HUNDRED
            for field, value in scores.items()
        }
    return {**scaled, KEY_OVERALL: on_hundred_scale(scores[KEY_OVERALL])}
