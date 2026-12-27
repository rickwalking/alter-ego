"""A picture we drew, changed only where a person asked for it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID


@dataclass(frozen=True, kw_only=True)
class PictureEdit:
    """What to change on ``source``, and the shape the answer needs ("1024x1536").

    ``job_id`` names the job of the image bridge, whose link to the picture ends in it.
    """

    job_id: UUID
    project_id: str
    prompt: str
    source: Path
    size: str


__all__ = ["PictureEdit"]
