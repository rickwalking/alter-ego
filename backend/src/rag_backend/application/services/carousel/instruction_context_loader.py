"""Instruction context assembly for carousel editorial agents.

The imperative rework framing is rendered once, in the instruction context; the content
prompt carries no second revision-notes block. The per-slide block also lists the
slide's copy limits, rendered from the contract values the validator enforces;
``slide_limits_text`` renders the same block for the POV content prompt.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from rag_backend.application.services.carousel.copy_budget_limits import (
    FieldLimit,
    LimitScope,
    limits_payload,
    slide_field_limits,
)
from rag_backend.application.services.carousel.phase_subagents import (
    PHASE_SUBAGENT_REGISTRY,
    SKILL_ROOT,
    SUBAGENT_CONTENT_DRAFTER,
    SUBAGENT_OUTLINE_PLANNER,
)
from rag_backend.application.services.carousel.presentation_policy import (
    CarouselPresentationPolicy,
    load_presentation_policy,
    render_presentation_policy_context,
)
from rag_backend.application.services.carousel.presentation_policy_range import (
    expand_policy_for_count,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    SlideTypePolicy,
)
from rag_backend.application.services.carousel_template.prompts import (
    build_slide_limits_block,
)
from rag_backend.domain.constants.carousel import CAROUSEL_PROMPT_VERSION_V3
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_OUTLINE,
)
from rag_backend.domain.constants.copy_budget_fit import (
    COPY_BUDGET_VAR_LIMITS,
    COPY_BUDGET_VAR_SLIDE_TYPE,
)
from rag_backend.domain.constants.presentation_policy import (
    DEFAULT_PRESENTATION_POLICY_VERSION,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.constants.runtime_skills import (
    read_runtime_shared_markdown,
    read_runtime_skill_markdown,
)

INSTRUCTION_CHECKSUM_PREFIX = "sha256"
INSTRUCTION_CONTEXT_MAX_CHARS = 12000
INSTRUCTION_TRUNCATION_MARKER = "\n[instruction context truncated]\n"

SECTION_SAFETY = "## Safety and factual sources"
SECTION_POLICY = "## Presentation policy and schema"
SECTION_LOCALE = "## Locale rules"
SECTION_SLIDE = "## Slide constraints"
SECTION_PERSONA = "## Persona voice"
SECTION_REVISION = "## Reviewer revision notes"
SECTION_SIBLING = "## Other slides in this carousel"
SECTION_PHASE_SKILL = "## Phase skill"
SECTION_SHARED = "## Shared standards"

REVISION_IMPERATIVE_HEADER = (
    "REGENERATION: your previous draft for this slide was REJECTED. You MUST apply "
    "every reviewer note below and change the copy accordingly. Do not return the "
    "previous text."
)
PREVIOUS_DRAFT_LABEL = "Previous rejected draft (change this):"
SIBLING_DISTINCTNESS_NOTE = (
    "Cover a distinct angle from these sibling slides. Do not repeat their framing, "
    "examples, statistics, or sentences."
)
_NONE_PLACEHOLDER = "None."
_PACK_INSTRUCTIONS = "{root}/packs/{pack}/{phase}.md"

PHASE_TO_SUBAGENT: dict[str, str] = {
    PHASE_OUTLINE: SUBAGENT_OUTLINE_PLANNER,
    PHASE_CONTENT: SUBAGENT_CONTENT_DRAFTER,
}


@dataclass(frozen=True)
class InstructionContextRequest:
    """Inputs for bounded editorial instruction context assembly.

    ``sibling_context`` (other slides' headings and key points) and the prior rejected
    draft are injected here so tail truncation drops the shared boilerplate added later
    before this cross-slide and rework context. ``slide_count`` is the project's deck
    size, so a ranged contract (POV, Radar IA v4) is rendered with the slide map the
    deck actually has. ``pack`` picks the phase instructions: the legacy pack reads the
    phase skills, every other pack its own file per phase.
    """

    phase: str
    locale: str
    persona_context: str = ""
    revision_notes: str = ""
    slide_number: int | None = None
    policy_version: str = DEFAULT_PRESENTATION_POLICY_VERSION
    prompt_version: str = CAROUSEL_PROMPT_VERSION_V3
    sibling_context: str = ""
    previous_draft: str = ""
    slide_count: int | None = None
    pack: str = PROMPT_PACK_LEGACY


@dataclass(frozen=True)
class SlideLimitsRequest:
    """Which slide of which contract, sized to the deck, to render limits for."""

    policy_version: str
    slide_number: int | None
    slide_count: int | None = None


@dataclass(frozen=True)
class InstructionContextResult:
    """Bounded instruction payload plus trace metadata."""

    instruction: str
    checksum: str
    policy_version: str
    policy_checksum: str
    prompt_version: str
    phase: str
    slide_number: int | None


class CarouselInstructionContextLoader:
    """Load phase skills, shared standards, and policy into one instruction string."""

    @staticmethod
    def load(request: InstructionContextRequest) -> InstructionContextResult:
        """Build bounded instruction context for an editorial phase."""
        policy = _sized_policy(
            load_presentation_policy(request.policy_version), request.slide_count
        )
        sections = [
            SECTION_SAFETY,
            _safety_block(),
            SECTION_POLICY,
            render_presentation_policy_context(policy),
            _schema_block(request.prompt_version),
            SECTION_LOCALE,
            _locale_block(request.locale),
        ]
        slide_block = _slide_block(request.slide_number, policy)
        if slide_block:
            sections.extend([SECTION_SLIDE, slide_block])
        sections.extend([
            SECTION_PERSONA,
            request.persona_context.strip() or "Default professional voice.",
            SECTION_REVISION,
            _revision_block(request.revision_notes, request.previous_draft),
            SECTION_SIBLING,
            _sibling_block(request.sibling_context),
        ])
        phase_skill, shared_files = _phase_resources(request.phase, request.pack)
        sections.extend([SECTION_PHASE_SKILL, phase_skill])
        for shared_path in shared_files:
            sections.extend([SECTION_SHARED, read_runtime_shared_markdown(shared_path)])
        instruction = _bound_instruction(
            "\n\n".join(section.strip() for section in sections if section)
        )
        return InstructionContextResult(
            instruction=instruction,
            checksum=_instruction_checksum(instruction),
            policy_version=policy.version,
            policy_checksum=policy.checksum,
            prompt_version=request.prompt_version,
            phase=request.phase,
            slide_number=request.slide_number,
        )


def _phase_resources(phase: str, pack: str) -> tuple[str, tuple[str, ...]]:
    if pack != PROMPT_PACK_LEGACY:
        path = _PACK_INSTRUCTIONS.format(root=SKILL_ROOT, pack=pack, phase=phase)
        return read_runtime_shared_markdown(path), ()
    subagent_name = PHASE_TO_SUBAGENT.get(phase)
    if subagent_name is None:
        msg = f"Unsupported editorial phase for instruction context: {phase}"
        raise ValueError(msg)
    for spec in PHASE_SUBAGENT_REGISTRY:
        if spec.name == subagent_name:
            return read_runtime_skill_markdown(spec.phase_skill), spec.shared_standards
    msg = f"Phase subagent not registered: {subagent_name}"
    raise ValueError(msg)


def _revision_block(revision_notes: str, previous_draft: str) -> str:
    """Imperative rework framing + previous rejected draft (single site)."""
    notes = revision_notes.strip()
    prior = previous_draft.strip()
    if not notes and not prior:
        return _NONE_PLACEHOLDER
    parts: list[str] = []
    if notes:
        parts.append(f"{REVISION_IMPERATIVE_HEADER}\n{notes}")
    if prior:
        parts.append(f"{PREVIOUS_DRAFT_LABEL}\n{prior}")
    return "\n\n".join(parts)


def _sibling_block(sibling_context: str) -> str:
    """Other slides' outline so each slide can differentiate its copy."""
    context = sibling_context.strip()
    if not context:
        return _NONE_PLACEHOLDER
    return f"{SIBLING_DISTINCTNESS_NOTE}\n{context}"


def _bound_instruction(text: str) -> str:
    if len(text) <= INSTRUCTION_CONTEXT_MAX_CHARS:
        return text
    keep = INSTRUCTION_CONTEXT_MAX_CHARS - len(INSTRUCTION_TRUNCATION_MARKER)
    return text[:keep] + INSTRUCTION_TRUNCATION_MARKER


def _instruction_checksum(instruction: str) -> str:
    digest = sha256(instruction.encode("utf-8")).hexdigest()
    return f"{INSTRUCTION_CHECKSUM_PREFIX}-{digest}"


def _safety_block() -> str:
    return (
        "Use only supplied research sources for factual claims. "
        "Do not invent statistics, quotes, or URLs."
    )


def _schema_block(prompt_version: str) -> str:
    return (
        f"Structured output must follow carousel/{prompt_version} prompt schema. "
        "Return JSON only. Use icon_name with Lucide allowlist values."
    )


def _locale_block(locale: str) -> str:
    return (
        f"Active locale: {locale}. "
        "Maintain bilingual structural parity when generating paired PT/EN copy."
    )


def _sized_policy(
    policy: CarouselPresentationPolicy, slide_count: int | None
) -> CarouselPresentationPolicy:
    """The contract sized to the deck; fixed contracts are returned as loaded."""
    if slide_count is None or not policy.slide_range.accepts(slide_count):
        return policy
    return expand_policy_for_count(policy, slide_count)


def _role_text(role: str | None) -> str:
    return f", role {role}" if role else ""


def _policy_slide(
    slide_number: int | None, policy: CarouselPresentationPolicy
) -> SlideTypePolicy | None:
    if slide_number is None:
        return None
    return next(
        (slide for slide in policy.slides if slide.slide_number == slide_number),
        None,
    )


def _slide_block(
    slide_number: int | None,
    policy: CarouselPresentationPolicy,
) -> str:
    if slide_number is None:
        return ""
    slide = _policy_slide(slide_number, policy)
    if slide is None:
        return f"Target slide {slide_number}."
    ratio = (
        f"copy_start_ratio={slide.copy_start_ratio}"
        if slide.copy_start_ratio is not None
        else "cta layout (no lower-third ratio)"
    )
    target = (
        f"Target slide {slide.slide_number} "
        f"({slide.slide_type}{_role_text(slide.role)}). "
        f"Image required: {slide.image_required}. {ratio}."
    )
    return (
        f"{target}\n{_limits_block(LimitScope(slide.slide_type, slide.role), policy)}"
    )


def slide_limits(request: SlideLimitsRequest) -> tuple[FieldLimit, ...]:
    """The limit of each field of this slide; none when the contract lacks it."""
    policy = _sized_policy(
        load_presentation_policy(request.policy_version), request.slide_count
    )
    slide = _policy_slide(request.slide_number, policy)
    if slide is None:
        return ()
    return slide_field_limits(LimitScope(slide.slide_type, slide.role), policy)


def slide_limits_text(request: SlideLimitsRequest) -> str:
    """This slide's "Copy limits of this slide" block, as the instruction carries it.

    The contract is sized to the deck like the instruction's; "" when the
    contract has no slide with that number. The POV content prompt renders it
    inline, before its answer format.
    """
    policy = _sized_policy(
        load_presentation_policy(request.policy_version), request.slide_count
    )
    slide = _policy_slide(request.slide_number, policy)
    if slide is None:
        return ""
    return _limits_block(LimitScope(slide.slide_type, slide.role), policy)


def _limits_block(scope: LimitScope, policy: CarouselPresentationPolicy) -> str:
    """This slide's copy limits, from the contract values the validator enforces."""
    return build_slide_limits_block({
        COPY_BUDGET_VAR_SLIDE_TYPE: scope.slide_type,
        COPY_BUDGET_VAR_LIMITS: limits_payload(scope, policy),
    })


__all__ = [
    "CarouselInstructionContextLoader",
    "InstructionContextRequest",
    "InstructionContextResult",
    "SlideLimitsRequest",
    "slide_limits",
    "slide_limits_text",
]
