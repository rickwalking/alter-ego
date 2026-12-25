"""Read the cover-photo ideas and scenes out of the model's JSON answers.

An answer is ``{"ideas": [...]}`` (or the bare list). An idea is kept when it is
``IDEA_MIN_LEN``-``IDEA_MAX_LEN`` characters once whitespace is collapsed, has no
markup characters or hex codes, names no clothes outside the usual kinds
(``cover_scene_rules``), and repeats neither the text nor the location
and pose of an earlier one, whichever answer that came in.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable

from rag_backend.application.services.blog.ai_envelope import strip_code_fence
from rag_backend.application.services.carousel.cover_scene_rules import (
    names_other_clothes,
    usual_wardrobe,
)
from rag_backend.domain.constants.cover_prompt_ideas import (
    IDEA_FORBIDDEN_CHARS,
    IDEA_HEX_PATTERN,
    IDEA_MAX_COUNT,
    IDEA_MAX_LEN,
    IDEA_MIN_LEN,
    KEY_IDEA_ANGLE,
    KEY_IDEA_LIGHT,
    KEY_IDEA_LOCATION,
    KEY_IDEA_POSE,
    KEY_IDEA_PROMPT,
    KEY_IDEA_WARDROBE,
    KEY_IDEAS,
)
from rag_backend.domain.constants.cover_scene import (
    SCENE_FIELD_MAX_LEN,
    SCENE_FIELD_MIN_LEN,
)
from rag_backend.domain.models.cover_scene import CoverScene

_HEX = re.compile(IDEA_HEX_PATTERN)
_IDEA_LENGTHS = (IDEA_MIN_LEN, IDEA_MAX_LEN)
_FIELD_LENGTHS = (SCENE_FIELD_MIN_LEN, SCENE_FIELD_MAX_LEN)


def _clean(raw: object, lengths: tuple[int, int] = _IDEA_LENGTHS) -> str | None:
    if not isinstance(raw, str):
        return None
    idea = " ".join(raw.split())
    shortest, longest = lengths
    if not shortest <= len(idea) <= longest:
        return None
    if any(char in idea for char in IDEA_FORBIDDEN_CHARS):
        return None
    if _HEX.search(idea):
        return None
    return idea


def _items(answer: str) -> list[object]:
    """The raw ideas of an LLM answer; [] if unparsable."""
    try:
        data = json.loads(strip_code_fence(answer))
    except json.JSONDecodeError:
        return []
    items = data.get(KEY_IDEAS) if isinstance(data, dict) else data
    return items if isinstance(items, list) else []


def _marks(item: object, idea: str) -> set[tuple[str, ...]]:
    """What a later idea may not repeat: the text, and the location and pose."""
    marks: set[tuple[str, ...]] = {(idea.casefold(),)}
    if isinstance(item, dict):
        scene = tuple(
            " ".join(str(item.get(key, "")).casefold().split())
            for key in (KEY_IDEA_LOCATION, KEY_IDEA_POSE)
        )
        if all(scene):
            marks.add(scene)
    return marks


def _usual_clothes(item: object, idea: str) -> bool:
    """Whether the brief, and the clothes field when there is one, may be offered."""
    if names_other_clothes(idea):
        return False
    wardrobe = item.get(KEY_IDEA_WARDROBE) if isinstance(item, dict) else None
    return not wardrobe or usual_wardrobe(str(wardrobe))


def merge_ideas(answers: Iterable[str]) -> list[str]:
    """The usable, distinct ideas of the answers in order, at most six."""
    ideas: list[str] = []
    seen: set[tuple[str, ...]] = set()
    for item in (item for answer in answers for item in _items(answer)):
        raw = item.get(KEY_IDEA_PROMPT) if isinstance(item, dict) else item
        idea = _clean(raw)
        if idea is None or not _usual_clothes(item, idea):
            continue
        marks = _marks(item, idea)
        if marks & seen:
            continue
        seen |= marks
        ideas.append(idea)
    return ideas[:IDEA_MAX_COUNT]


def parse_ideas(answer: str) -> list[str]:
    """The usable, distinct ideas of one answer (at most six); [] if unparsable."""
    return merge_ideas([answer])


def _cover_scene(item: object) -> CoverScene | None:
    """An object idea with its brief and every choice usable, else None."""
    if not isinstance(item, dict):
        return None
    prompt = _clean(item.get(KEY_IDEA_PROMPT))
    location = _clean(item.get(KEY_IDEA_LOCATION), _FIELD_LENGTHS)
    wardrobe = _clean(item.get(KEY_IDEA_WARDROBE), _FIELD_LENGTHS)
    pose = _clean(item.get(KEY_IDEA_POSE), _FIELD_LENGTHS)
    angle = _clean(item.get(KEY_IDEA_ANGLE), _FIELD_LENGTHS)
    light = _clean(item.get(KEY_IDEA_LIGHT), _FIELD_LENGTHS)
    if not (prompt and location and wardrobe and pose and angle and light):
        return None
    return CoverScene(
        location=location,
        wardrobe=wardrobe,
        pose=pose,
        angle=angle,
        light=light,
        prompt=prompt,
    )


def parse_scenes(answer: str) -> list[CoverScene]:
    """The complete scenes of an LLM answer, in order; [] if unparsable."""
    scenes = [_cover_scene(item) for item in _items(answer)]
    return [scene for scene in scenes if scene is not None]


__all__ = ["merge_ideas", "parse_ideas", "parse_scenes"]
