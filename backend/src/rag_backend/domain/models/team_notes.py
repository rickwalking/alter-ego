"""The team behind a carousel's steps, and how the studio asked each one to work."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class StudioRole(StrEnum):
    """Who does each step. The autopilot approves steps and writes nothing."""

    RESEARCH = "research"
    STORY = "story"
    WRITING = "writing"
    DESIGN = "design"
    REVIEW = "review"
    AUTOPILOT = "autopilot"


@dataclass(frozen=True, kw_only=True)
class TeamNotes:
    """How each step should be done; empty leaves its prompts as they are."""

    research: str = ""
    story: str = ""
    writing: str = ""
    design: str = ""
    review: str = ""


NO_NOTES = TeamNotes()

__all__ = ["NO_NOTES", "StudioRole", "TeamNotes"]
