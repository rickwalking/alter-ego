"""The points a model wrote for its slide."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.agents.input_sanitizer import sanitize_display_input
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.constants.carousel_presentation import (
    LUCIDE_ICON_ALLOWLIST,
    MIN_SUMMARY_POINTS,
)
from rag_backend.domain.constants.presentation_roles import POINT_LIST_OF_ROLE
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.models.pov_prompts import SlidePolicyContext
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.infrastructure.llm.json_utils import extract_json

POINTS_PROMPT_DOMAIN = "carousel_points"
POINTS_PROMPT_NAME = "request"
POINTS_PROMPT_VERSION = "v3"
_POINTS_KEYS = ("summary_points", "points")
_OWN_POINTS = 4
_ICON = "icon_name"
_TITLE = "title"
_BODY = "body"
_TITLE_END = ".;:, "


@dataclass(frozen=True)
class PointList:
    """The list a slide's points belong to, and how many it takes."""

    name: str
    most: int


def point_list_for(
    scope: PromptScope, policy: SlidePolicyContext | None
) -> PointList | None:
    """The list the slide's role asks for; None for a slide without points."""
    if policy is None:
        return None
    role = policy.pov.role if policy.pov is not None else policy.role
    name = POINT_LIST_OF_ROLE.get(role)
    if name is None:
        return None
    own = scope.mode_pack == PROMPT_PACK_LEGACY
    return PointList(name, _OWN_POINTS if own else MIN_SUMMARY_POINTS)


def points_request(
    scope: PromptScope, policy: SlidePolicyContext | None, style_guide: str = ""
) -> str:
    """What to add to a content prompt that has no place for the slide's points.

    Only the personal news prompt lacks one; its pack is released and never changes.
    ``style_guide`` is how the persona speaks: the later rewrite in that voice reaches
    the main text only, and the voice is judged on the points too.
    """
    if policy is None or policy.pov is not None:
        return ""
    if scope.mode_pack != PROMPT_PACK_LEGACY or point_list_for(scope, policy) is None:
        return ""
    text, _ = render_prompt(
        POINTS_PROMPT_DOMAIN,
        POINTS_PROMPT_NAME,
        {"role": policy.role, "style_guide": style_guide.strip()},
        version=POINTS_PROMPT_VERSION,
    )
    return text


def _text(value: object) -> str:
    return sanitize_display_input(value).strip() if isinstance(value, str) else ""


def _point(item: object) -> dict[str, object] | None:
    if not isinstance(item, dict):
        return None
    title = _text(item.get(_TITLE)).rstrip(_TITLE_END)
    body = _text(item.get(_BODY))
    if not title or not body:
        return None
    icon = _text(item.get(_ICON))
    known = {_ICON: icon} if icon in LUCIDE_ICON_ALLOWLIST else {}
    return {**known, _TITLE: title, _BODY: body}


def written_points(raw: str, most: int = MIN_SUMMARY_POINTS) -> list[dict[str, object]]:
    """The complete points of the answer; empty when it has fewer than a slide needs.

    Fewer are of no use: the slide then takes its points from the outline. An icon the
    slides cannot draw is left out, and so is any point beyond ``most``.
    """
    data = extract_json(raw)
    answer = data if isinstance(data, dict) else {}
    items = next((found for key in _POINTS_KEYS if (found := answer.get(key))), None)
    points = [_point(item) for item in (items if isinstance(items, list) else [])]
    complete = [point for point in points if point is not None]
    return complete[:most] if len(complete) >= MIN_SUMMARY_POINTS else []


__all__ = ["PointList", "point_list_for", "points_request", "written_points"]
