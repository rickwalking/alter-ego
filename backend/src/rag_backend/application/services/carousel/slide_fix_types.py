"""Types of the autopilot model fix of failing slides.

The editorial facade injects the model (``SlideRewriter``) and the persona
voice scorer (``VoiceScorer``), so the application layer imports neither the
agents nor the infrastructure.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from rag_backend.application.services.carousel.copy_budget_fit_llm import (
    CopyBudgetFitter,
)
from rag_backend.application.services.carousel.owner_autofix_plan import (
    AutofixContext,
)
from rag_backend.domain.constants.persona import VOICE_MATCH_MIN_SCORE
from rag_backend.domain.constants.slide_fix import (
    AUTOFIX_ESCALATION_ATTEMPTS,
    AUTOFIX_MODEL_ATTEMPTS,
    MODEL_ROLE_FAST,
)
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE, PromptScope


class SlideRewriter(Protocol):
    """One model call: the slide-fix prompt in, the raw answer out."""

    async def rewrite(self, prompt: str) -> str:
        """Raises on a transport or provider failure."""
        ...


class VoiceScorer(Protocol):
    """The persona's voice-match score (0-100) of one slide's PT copy."""

    async def score(self, text: str) -> float | None:
        """None when the judge gave no score; may raise."""
        ...


@dataclass(frozen=True)
class SlideFixSettings:
    """How hard to try: attempts per slide, parallel slides, the voice floor.

    ``escalation_attempts`` more attempts run on ``escalation_rewriter``
    (the reasoning model) after ``attempts`` failed ones. ``seconds`` bounds the whole
    deck: an attempt it cuts short is dropped, and what is fixed by then is kept.
    """

    attempts: int = AUTOFIX_MODEL_ATTEMPTS
    escalation_attempts: int = AUTOFIX_ESCALATION_ATTEMPTS
    concurrency: int = 1
    voice_floor: float = VOICE_MATCH_MIN_SCORE
    seconds: float | None = None


@dataclass(frozen=True)
class VoiceNotes:
    """What the judge asked to change, by the copy it read."""

    by_text: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def remember(self, text: str, suggestions: object) -> None:
        """Keep the judge's ``suggestions`` for ``text``; anything but text is left."""
        if isinstance(suggestions, list):
            notes = (note for note in suggestions if isinstance(note, str))
            self.by_text[text] = tuple(note.strip() for note in notes if note.strip())

    def of(self, text: str) -> tuple[str, ...]:
        """The notes on ``text``; none when it was not judged."""
        return self.by_text.get(text, ())


@dataclass(frozen=True)
class SlideShortener:
    """The model that shortens an over-long field, and the phrases it may not add."""

    fitter: CopyBudgetFitter
    forbidden_phrases: tuple[str, ...] = ()


@dataclass(frozen=True)
class SlideFixTools:
    """The models, the optional voice scorer and the persona style guide.

    With ``notes`` the rewriter also reads what the judge asked to change. Only a
    company's carousel has them. ``shortener`` cuts what a rewrite left over its limit.
    """

    rewriter: SlideRewriter
    scorer: VoiceScorer | None = None
    style_guide: str = ""
    escalation_rewriter: SlideRewriter | None = None
    prompts: PromptScope = LEGACY_SCOPE
    notes: VoiceNotes | None = None
    shortener: SlideShortener | None = None


@dataclass(frozen=True)
class SlideIssue:
    """One failing check of one slide: a blocking rule or the voice floor.

    ``from_profile`` marks a claim rule or banned wording of a company's profile.
    """

    code: str
    message: str
    locale: str = ""
    field: str = ""
    from_profile: bool = False


@dataclass(frozen=True)
class SlideTarget:
    """A slide to fix: its record, what fails, its voice score and role.

    ``unscored_ticks`` > 0 means the stored score is stale (the
    judge gave no score for the current copy on that many ticks): the copy
    is re-scored before any rewrite. ``source`` is what the slide cites, on a deck
    that must cite. ``by_person``: a person wrote its Portuguese words, or it draws
    none, so its voice score is no issue until they change.
    """

    slide_index: int
    record: dict[str, object]
    issues: tuple[SlideIssue, ...]
    score: float | None = None
    role: str = ""
    unscored_ticks: int = 0
    source: str = ""
    by_person: bool = False


@dataclass(frozen=True)
class DeckContext:
    """The whole checkpoint copy a candidate slide is validated against.

    ``state`` carries the claim rules frozen on a company's carousel.
    """

    records: list[dict[str, object]]
    policy_version: str
    autofix: AutofixContext
    scored: bool
    state: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class FixAttempt:
    """One model attempt on one slide, for the per-attempt log.

    ``score`` is the voice score of its copy, ``refused`` the rules it newly broke.
    """

    slide_index: int
    attempt: int
    rules_before: tuple[str, ...]
    rules_after: tuple[str, ...]
    outcome: str
    model_role: str = MODEL_ROLE_FAST
    score: float | None = None
    refused: tuple[str, ...] = ()
    seconds: float = 0.0


@dataclass(frozen=True)
class SlideFixResult:
    """Where one slide ended: fixed or not, its copy, score and attempts.

    A fixed slide whose copy the judge could not score keeps its
    old ``score`` and counts ``unscored_ticks`` (> 0) for a re-score.
    ``improved``: not fixed, but ``record`` is the best attempt and breaks fewer
    copy rules than the stored slide, or on a company's deck scores clearly higher, so it is
    written too.
    """

    slide_index: int
    fixed: bool
    record: dict[str, object]
    issues: tuple[SlideIssue, ...]
    attempts: tuple[FixAttempt, ...]
    score: float | None = None
    unscored_ticks: int = 0
    improved: bool = False


@dataclass(frozen=True)
class SlideFixCommand:
    """Fix one carousel's failing slides at the lock version the caller read."""

    project_id: str
    expected_version: int
    phase: str


@dataclass(frozen=True)
class SlideFixOutcome:
    """``status`` is ``AUTOFIX_STATUS_*``; ``results`` cover every target."""

    status: str
    results: tuple[SlideFixResult, ...] = ()
    unfixable_rules: tuple[str, ...] = ()


__all__ = [
    "DeckContext",
    "FixAttempt",
    "SlideFixCommand",
    "SlideFixOutcome",
    "SlideFixResult",
    "SlideFixSettings",
    "SlideFixTools",
    "SlideIssue",
    "SlideRewriter",
    "SlideShortener",
    "SlideTarget",
    "VoiceNotes",
    "VoiceScorer",
]
