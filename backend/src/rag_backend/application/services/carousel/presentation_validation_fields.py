"""Field-level deterministic validators for carousel presentation payloads."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from rag_backend.application.services.carousel.label_scaffolding import (
    has_scaffold_labels,
)
from rag_backend.application.services.carousel.presentation_policy import (
    CarouselPresentationPolicy,
    TextBudget,
)
from rag_backend.application.services.carousel.sentence_case import strip_html_tags
from rag_backend.domain.constants.carousel_presentation import (
    LIST_BODY_MAX_CHARACTERS,
    LIST_BODY_MAX_LINES,
    VIOLATION_BODY_TOO_LONG,
    VIOLATION_CLOSING_ACTIONS_MISSING,
    VIOLATION_COPY_TOO_MANY_LINES,
    VIOLATION_DASH_PUNCTUATION_FORBIDDEN,
    VIOLATION_DRAFTING_SCAFFOLD_PRESENT,
    VIOLATION_HEADING_TOO_LONG,
    VIOLATION_ICON_NAME_NOT_ALLOWLISTED,
    VIOLATION_SUMMARY_POINTS_MISSING,
    VIOLATION_VISIBLE_EMOJI_FORBIDDEN,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.domain.models.carousel_presentation_adapters import (
    resolve_structured_item_icon_name,
)

_EM_DASH = "\u2014"
_EN_DASH = "\u2013"
_EMOJI_PATTERN = re.compile(
    r"[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F600-\U0001F64F]",
    flags=re.UNICODE,
)

_SLIDE_TYPE_INTRO = "intro"
_SLIDE_TYPE_SUMMARY = "summary"
_SLIDE_TYPE_CONTENT = "content"
_SLIDE_TYPE_CLOSING = "closing"

_BUDGET_KEY_INTRO_HEADING = "intro_heading"
_BUDGET_KEY_SUMMARY_HEADING = "summary_heading"
_BUDGET_KEY_CONTENT_HEADING = "content_heading"
_BUDGET_KEY_CONTENT_BODY = "content_body"
_BUDGET_KEY_INTRO_SUBTITLE = "intro_subtitle"
_LIST_BODIES: dict[str, tuple[str, str]] = {
    _SLIDE_TYPE_SUMMARY: ("summary_body", VIOLATION_SUMMARY_POINTS_MISSING),
    _SLIDE_TYPE_CLOSING: ("closing_body", VIOLATION_CLOSING_ACTIONS_MISSING),
}
_LIST_BODY_BUDGET = TextBudget(
    max_characters=LIST_BODY_MAX_CHARACTERS, max_lines=LIST_BODY_MAX_LINES
)

_ITEM_FIELD_TITLE = "title"
_ITEM_FIELD_BODY = "body"


def contains_visible_emoji(text: str) -> bool:
    """Return True when visible copy includes decorative emoji."""
    return bool(_EMOJI_PATTERN.search(text))


def contains_forbidden_dash(text: str) -> bool:
    """Return True when visible copy includes em dash or en dash."""
    return _EM_DASH in text or _EN_DASH in text


def contains_drafting_scaffold(text: str) -> bool:
    """Return True when visible copy includes drafting scaffold labels.

    The shared detector covers locale markers in every variant
    (``**PT-BR**``, ``PT:``, ``**EN:**``, a bare ``EN`` line) and field labels
    (``Heading:``, ``Body:``, ``CTA creator:``, ``Summary:``, ``TL;DR:``, …).
    Positional rules are shared with the stripper, so every flagged text is
    deterministically repairable: bold labels count anywhere, plain labels and
    locale markers only at a line start or as a whole-line marker (a
    mid-sentence plain "body:" is real copy, not scaffolding).
    """
    return has_scaffold_labels(text)


def first_cased_alpha(text: str) -> str | None:
    """Return the first alphabetic character a reader sees in text.

    HTML tags are not copy, so the letters of ``<strong>`` never count.
    """
    for char in strip_html_tags(text):
        if char.isalpha():
            return char
    return None


@dataclass(frozen=True)
class ValidationFieldContext:
    """Shared context for field-level validators."""

    text: str = ""
    field: str = ""
    locale: str | None = None
    slide_index: int | None = None
    budget: TextBudget | None = None
    too_long_code: str = ""
    icon_name: str | None = None
    allowlist: frozenset[str] = frozenset()
    items: object = None
    title_budget: TextBudget | None = None
    body_budget: TextBudget | None = None
    field_prefix: str = ""


def validate_visible_field(
    ctx: ValidationFieldContext,
) -> list[SlideValidationViolation]:
    """Validate visible text fields for emoji, dash, and scaffold rules."""
    violations: list[SlideValidationViolation] = []
    if contains_visible_emoji(ctx.text):
        violations.append(
            SlideValidationViolation(
                code=VIOLATION_VISIBLE_EMOJI_FORBIDDEN,
                message="Visible text must not contain decorative emoji",
                slide_index=ctx.slide_index,
                locale=ctx.locale,
                field=ctx.field,
            )
        )
    if contains_forbidden_dash(ctx.text):
        violations.append(
            SlideValidationViolation(
                code=VIOLATION_DASH_PUNCTUATION_FORBIDDEN,
                message="Visible text must not contain em dash or en dash",
                slide_index=ctx.slide_index,
                locale=ctx.locale,
                field=ctx.field,
            )
        )
    if contains_drafting_scaffold(ctx.text):
        violations.append(
            SlideValidationViolation(
                code=VIOLATION_DRAFTING_SCAFFOLD_PRESENT,
                message="Visible copy must not contain locale markers or drafting field labels",
                slide_index=ctx.slide_index,
                locale=ctx.locale,
                field=ctx.field,
            )
        )
    return violations


def count_rendered_lines(text: str) -> int:
    """Count non-empty rendered lines in visible copy."""
    stripped = text.strip()
    if not stripped:
        return 0
    lines = [line for line in stripped.splitlines() if line.strip()]
    return len(lines) if lines else 1


def validate_copy_budget(
    ctx: ValidationFieldContext,
) -> SlideValidationViolation | None:
    """Validate character and optional line budgets for a field."""
    if ctx.budget is None:
        msg = "budget is required for this validator"
        raise ValueError(msg)
    if len(ctx.text) > ctx.budget.max_characters:
        return SlideValidationViolation(
            code=ctx.too_long_code,
            message=(
                f"{ctx.field} exceeds max {ctx.budget.max_characters} characters "
                f"(got {len(ctx.text)})"
            ),
            slide_index=ctx.slide_index,
            locale=ctx.locale,
            field=ctx.field,
        )
    if ctx.budget.max_lines is not None:
        line_count = count_rendered_lines(ctx.text)
        if line_count > ctx.budget.max_lines:
            return SlideValidationViolation(
                code=VIOLATION_COPY_TOO_MANY_LINES,
                message=(
                    f"{ctx.field} exceeds max {ctx.budget.max_lines} rendered lines "
                    f"(got {line_count})"
                ),
                slide_index=ctx.slide_index,
                locale=ctx.locale,
                field=ctx.field,
            )
    return None


def validate_icon_name(
    ctx: ValidationFieldContext,
) -> list[SlideValidationViolation]:
    """Validate structured Lucide icon_name markers."""
    if ctx.icon_name is None or not ctx.icon_name.strip():
        return []
    normalized = ctx.icon_name.strip()
    violations: list[SlideValidationViolation] = []
    if contains_visible_emoji(normalized):
        violations.append(
            SlideValidationViolation(
                code=VIOLATION_VISIBLE_EMOJI_FORBIDDEN,
                message="Structured icon markers must not use emoji",
                slide_index=ctx.slide_index,
                locale=ctx.locale,
                field=ctx.field,
            )
        )
    if normalized not in ctx.allowlist:
        violations.append(
            SlideValidationViolation(
                code=VIOLATION_ICON_NAME_NOT_ALLOWLISTED,
                message=f"icon_name {normalized!r} is not in the Lucide allowlist",
                slide_index=ctx.slide_index,
                locale=ctx.locale,
                field=ctx.field,
            )
        )
    return violations


def validate_structured_items(
    ctx: ValidationFieldContext,
) -> list[SlideValidationViolation]:
    """Validate structured feature/summary/action item lists."""
    if not isinstance(ctx.items, list) or not ctx.items:
        return []
    violations: list[SlideValidationViolation] = []
    for index, item in enumerate(ctx.items):
        if not isinstance(item, Mapping):
            continue
        icon_name = resolve_structured_item_icon_name(item)
        violations.extend(
            validate_icon_name(
                ValidationFieldContext(
                    icon_name=icon_name,
                    allowlist=ctx.allowlist,
                    field=f"{ctx.field_prefix}[{index}].icon_name",
                    locale=ctx.locale,
                    slide_index=ctx.slide_index,
                )
            )
        )
        title = str(item.get(_ITEM_FIELD_TITLE) or "")
        body = str(item.get(_ITEM_FIELD_BODY) or "")
        violations.extend(
            validate_visible_field(
                ValidationFieldContext(
                    text=title,
                    field=f"{ctx.field_prefix}[{index}].title",
                    locale=ctx.locale,
                    slide_index=ctx.slide_index,
                )
            )
        )
        violations.extend(
            validate_visible_field(
                ValidationFieldContext(
                    text=body,
                    field=f"{ctx.field_prefix}[{index}].body",
                    locale=ctx.locale,
                    slide_index=ctx.slide_index,
                )
            )
        )
        if ctx.title_budget is not None:
            budget_violation = validate_copy_budget(
                ValidationFieldContext(
                    text=title,
                    field=f"{ctx.field_prefix}[{index}].title",
                    budget=ctx.title_budget,
                    too_long_code=VIOLATION_HEADING_TOO_LONG,
                    locale=ctx.locale,
                    slide_index=ctx.slide_index,
                )
            )
            if budget_violation is not None:
                violations.append(budget_violation)
        if ctx.body_budget is not None:
            budget_violation = validate_copy_budget(
                ValidationFieldContext(
                    text=body,
                    field=f"{ctx.field_prefix}[{index}].body",
                    budget=ctx.body_budget,
                    too_long_code=VIOLATION_BODY_TOO_LONG,
                    locale=ctx.locale,
                    slide_index=ctx.slide_index,
                )
            )
            if budget_violation is not None:
                violations.append(budget_violation)
    return violations


def heading_budget_for_slide_type(
    slide_type: str,
    policy: CarouselPresentationPolicy,
) -> TextBudget | None:
    """Resolve heading budget for a slide type."""
    if slide_type == _SLIDE_TYPE_INTRO:
        return policy.copy_budgets.get(_BUDGET_KEY_INTRO_HEADING)
    if slide_type == _SLIDE_TYPE_SUMMARY:
        return policy.copy_budgets.get(_BUDGET_KEY_SUMMARY_HEADING)
    if slide_type == _SLIDE_TYPE_CONTENT:
        return policy.copy_budgets.get(_BUDGET_KEY_CONTENT_HEADING)
    return policy.copy_budgets.get(_BUDGET_KEY_CONTENT_HEADING)


def _list_body_budget(
    slide_type: str, policy: CarouselPresentationPolicy
) -> TextBudget | None:
    """The room for the text above a list; None when the contract asks for no list.

    A contract may set its own; the ones in use never named this text.
    """
    named = _LIST_BODIES.get(slide_type)
    if named is None or named[1] not in policy.rule_severities:
        return None
    return policy.copy_budgets.get(named[0], _LIST_BODY_BUDGET)


def body_budget_for_slide_type(
    slide_type: str,
    policy: CarouselPresentationPolicy,
) -> TextBudget | None:
    """Resolve body budget for a slide type."""
    if slide_type == _SLIDE_TYPE_CONTENT:
        return policy.copy_budgets.get(_BUDGET_KEY_CONTENT_BODY)
    if slide_type == _SLIDE_TYPE_INTRO:
        return policy.copy_budgets.get(_BUDGET_KEY_INTRO_SUBTITLE)
    return _list_body_budget(slide_type, policy)


__all__ = [
    "ValidationFieldContext",
    "body_budget_for_slide_type",
    "contains_drafting_scaffold",
    "contains_forbidden_dash",
    "contains_visible_emoji",
    "count_rendered_lines",
    "first_cased_alpha",
    "heading_budget_for_slide_type",
    "validate_copy_budget",
    "validate_icon_name",
    "validate_structured_items",
    "validate_visible_field",
]
