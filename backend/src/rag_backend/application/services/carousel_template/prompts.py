"""Prompt building functions for carousel template generation."""

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.registry import (
    drawn_template,
)
from rag_backend.application.services.carousel_template.identity import (
    signs_its_texts,
    slide_identity,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.content_mode import DEFAULT_CONTENT_MODE
from rag_backend.domain.constants.image_style_prompts import (
    IMAGE_STYLE_PROMPT_DOMAIN,
    IMAGE_STYLE_PROMPT_VERSION,
)
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_AUTHOR,
    PROMPT_PACK_LEGACY,
    PromptCapability,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.copy_sanitize import sanitize_model_copy
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.prompt_scope import (
    LEGACY_SCOPE,
    PackVoice,
    PromptScope,
    RenderedPrompt,
    VoiceStyle,
)
from rag_backend.domain.models.team_notes import NO_NOTES, TeamNotes
from rag_backend.modules.business_profile import (
    ProfilePersona,
    VoiceMode,
    carousel_profile,
    is_studio_key,
)


def build_title_prompt(project: CarouselProject, research_context: str) -> str:
    from rag_backend.agents.prompts.registry import render_prompt

    prompt_text, _ = render_prompt(
        "carousel",
        "title_prompt",
        variables={
            "topic": project.topic,
            "audience": project.audience,
            "niche": project.niche,
            "research_context": research_context,
        },
        version="v2",
    )
    return prompt_text


def build_content_prompt(project: CarouselProject, research_context: str) -> str:
    from rag_backend.agents.prompts.registry import render_prompt
    from rag_backend.application.services.carousel.theme_resolver import (
        resolve_theme,
    )

    theme = resolve_theme(project)
    language_name = (
        "Brazilian Portuguese (informal but professional)"
        if project.language == "pt-BR"
        else "English (professional, direct)"
    )

    prompt_text, _ = render_prompt(
        "carousel",
        "content_prompt",
        variables={
            "topic": project.topic,
            "title": project.title,
            "subtitle": project.subtitle,
            "audience": project.audience,
            "research_context": research_context,
            "primary_color": theme["primary"],
            "accent_color": theme["accent"],
            "background_color": theme["background"],
            "language_name": language_name,
        },
        version="v2",
    )
    return prompt_text


def build_caption_prompt(
    project: CarouselProject,
    slide_headings: list[tuple[int, str]],
    slide_texts: tuple[str, ...] = (),
) -> RenderedPrompt:
    """The caption prompt of a studio that told its writer nothing."""
    return caption_prompt(
        project, CaptionSource(headings=slide_headings, texts=slide_texts)
    )


@dataclass(frozen=True, kw_only=True)
class CaptionSource:
    """What a caption is written from, and how the studio asked for the writing."""

    headings: list[tuple[int, str]]
    texts: tuple[str, ...] = ()
    notes: TeamNotes = NO_NOTES


def caption_prompt(project: CarouselProject, source: CaptionSource) -> RenderedPrompt:
    """The caption prompt of the project's pack and mode.

    A "Ponto de Vista" project gives the slide-1 hook and the owner's thesis; the
    source footer of a ``pov_news`` project is appended by code afterwards. The first
    personal prompts take the titles only; every other caption reads the slide texts.
    """
    from rag_backend.agents.prompts.registry import (  # integrity-ok: baselined pair
        render_scoped_prompt,
    )
    from rag_backend.domain.constants.carousel_cta import DEFAULT_CTA_GOAL
    from rag_backend.domain.content_mode import is_pov_family

    slide_headings = source.headings
    cta_goal = project.cta_goal or DEFAULT_CTA_GOAL
    variables: dict[str, object] = {
        "title": project.title,
        "slide_headings": slide_headings,
        "cta_goal": cta_goal,
        "cta_sentence": slide_identity(project).cta_sentence(cta_goal, LANGUAGE_PT),
    }
    if is_pov_family(project.content_mode):
        variables = {
            "hook": slide_headings[0][1] if slide_headings else project.hook_text or "",
            "thesis": project.pov_thesis or "",
            "slide_headings": slide_headings,
            "cta_goal": cta_goal,
        }
    scope = replace(project_prompts(project), notes=source.notes)
    if scope.prompt_files == PROMPT_PACK_AUTHOR:
        variables["topic"] = sanitize_model_copy(project.topic)
        variables["audience"] = sanitize_model_copy(project.audience)
    if scope.mode_pack != PROMPT_PACK_LEGACY:
        variables["slide_texts"] = source.texts
    return render_scoped_prompt(scope, PromptCapability.CAPTION, variables)


def _voice_style(persona: ProfilePersona) -> VoiceStyle:
    tone = persona.tone_attributes
    return VoiceStyle(
        tone_formal=tone.formal,
        tone_conversational=tone.conversational,
        tone_humorous=tone.humorous,
        sentence_structure=persona.sentence_structure_preferences,
        paragraph_style=persona.paragraph_style,
        opinion_expression=persona.opinion_expression,
        expertise_areas=persona.expertise_areas,
        preferred_phrases=persona.preferred_phrases,
    )


def project_prompts(project: CarouselProject) -> PromptScope:
    """The prompt pack of the project's business profile, and its content mode."""
    profile = carousel_profile(project)
    scope = PromptScope(
        pack=profile.editorial.prompt_pack,
        mode=project.content_mode or DEFAULT_CONTENT_MODE,
        draws_objects=drawn_template(project) == TEMPLATE_ETIQUETA,
        other_author=signs_its_texts(project),
    )
    if scope.pack == PROMPT_PACK_LEGACY:
        return scope
    persona = profile.persona
    voice = PackVoice(
        profile_name=profile.identity.persona_name,
        signer=profile.identity.creator_name if is_studio_key(profile.key) else "",
        speaks_as_person=profile.identity.voice_mode is VoiceMode.PERSONAL,
        forbidden_phrases=persona.forbidden_phrases if persona else (),
        style=_voice_style(persona) if persona else None,
    )
    return replace(scope, voice=voice)


def build_slide_translation_prompt(
    prompts: PromptScope, slides_json: str, quality_rubric: str
) -> RenderedPrompt:
    """PT -> EN slide translation prompt, with the contract's quality rubric.

    It also translates the TL;DR strip and the structured item texts.
    """
    from rag_backend.agents.prompts.registry import (  # integrity-ok: baselined pair
        render_scoped_prompt,
    )

    return render_scoped_prompt(
        prompts,
        PromptCapability.TRANSLATION,
        {"slides_json": slides_json, "quality_rubric": quality_rubric},
    )


def build_autofix_retranslate_prompt(items_json: str) -> str:
    """Re-translate the EN texts the owner autofix found untranslated.

    Same baselined lazy registry import as the builders above.
    """
    from rag_backend.agents.prompts.registry import (  # integrity-ok: baselined pair
        render_prompt,
    )
    from rag_backend.domain.constants.carousel_autofix import (
        AUTOFIX_PROMPT_DOMAIN,
        AUTOFIX_PROMPT_NAME,
        AUTOFIX_PROMPT_VERSION,
    )

    prompt_text, _ = render_prompt(
        AUTOFIX_PROMPT_DOMAIN,
        AUTOFIX_PROMPT_NAME,
        variables={"items_json": items_json},
        version=AUTOFIX_PROMPT_VERSION,
    )
    return prompt_text


def build_slide_fix_prompt(
    variables: dict[str, object], prompts: PromptScope = LEGACY_SCOPE
) -> str:
    """Rewrite one failing slide (autopilot model fix), in the voice of its pack.

    Same baselined lazy registry import as the builders above.
    """
    from rag_backend.agents.prompts.registry import (  # integrity-ok: baselined pair
        render_prompt,
        render_scoped_prompt,
        with_team_notes,
    )
    from rag_backend.domain.constants.slide_fix import (
        SLIDE_FIX_PROMPT_DOMAIN,
        SLIDE_FIX_PROMPT_NAME,
        SLIDE_FIX_PROMPT_VERSION,
    )

    if prompts.mode_pack != PROMPT_PACK_LEGACY:
        return render_scoped_prompt(prompts, PromptCapability.SLIDE_FIX, variables).text
    prompt_text, _ = render_prompt(
        SLIDE_FIX_PROMPT_DOMAIN,
        SLIDE_FIX_PROMPT_NAME,
        variables=variables,
        version=SLIDE_FIX_PROMPT_VERSION,
    )
    return with_team_notes(prompts, PromptCapability.SLIDE_FIX, prompt_text)


def build_gate_field_repair_prompt(variables: dict[str, object]) -> str:
    """Rewrite only the fields the content gate blocked.

    Same baselined lazy registry import as the builders above.
    """
    from rag_backend.agents.prompts.registry import (  # integrity-ok: baselined pair
        render_prompt,
    )
    from rag_backend.domain.constants.content_gate_repair import (
        GATE_REPAIR_PROMPT_DOMAIN,
        GATE_REPAIR_PROMPT_NAME,
        GATE_REPAIR_PROMPT_VERSION,
    )

    prompt_text, _ = render_prompt(
        GATE_REPAIR_PROMPT_DOMAIN,
        GATE_REPAIR_PROMPT_NAME,
        variables=variables,
        version=GATE_REPAIR_PROMPT_VERSION,
    )
    return prompt_text


def _render(
    where: tuple[str, str, str], variables: dict[str, object]
) -> tuple[str, dict[str, object]]:
    """The text and model config of the (domain, name, version) prompt.

    Same baselined lazy registry import as the builders above.
    """
    from rag_backend.agents.prompts.registry import (  # integrity-ok: baselined pair
        render_prompt,
    )

    domain, name, version = where
    return render_prompt(domain, name, variables=variables, version=version)


def _render_copy_budget_prompt(
    name: str, variables: dict[str, object], version: str
) -> tuple[str, dict[str, object]]:
    from rag_backend.domain.constants.copy_budget_fit import COPY_BUDGET_PROMPT_DOMAIN

    return _render((COPY_BUDGET_PROMPT_DOMAIN, name, version), variables)


def image_style_text(name: str, variables: dict[str, object]) -> str:
    """What the image model is told about a style or a scene, on one line."""
    where = (IMAGE_STYLE_PROMPT_DOMAIN, name, IMAGE_STYLE_PROMPT_VERSION)
    return " ".join(_render(where, variables)[0].split())


def build_copy_budget_fit_prompt(
    variables: dict[str, object],
) -> tuple[str, dict[str, object]]:
    """Shorten only the fields over their copy limit; the text and its model config."""
    from rag_backend.domain.constants.copy_budget_fit import (
        COPY_BUDGET_PROMPT_FIT,
        COPY_BUDGET_PROMPT_VERSION,
    )

    return _render_copy_budget_prompt(
        COPY_BUDGET_PROMPT_FIT, variables, COPY_BUDGET_PROMPT_VERSION
    )


def build_slide_limits_block(variables: dict[str, object]) -> str:
    """This slide's copy limits for the drafting instruction and the POV prompt."""
    from rag_backend.domain.constants.copy_budget_fit import (
        COPY_BUDGET_LIMITS_PROMPT_VERSION,
        COPY_BUDGET_PROMPT_LIMITS,
    )

    return _render_copy_budget_prompt(
        COPY_BUDGET_PROMPT_LIMITS, variables, COPY_BUDGET_LIMITS_PROMPT_VERSION
    )[0]
