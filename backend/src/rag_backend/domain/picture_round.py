"""Which pictures one round of drawing may change.

A round is a list of slides and an id. A listed slide is drawn once, whatever its prompt
was before; every other slide keeps the picture it has, even when its prompt reads
differently now.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, MutableMapping
from dataclasses import dataclass
from uuid import uuid4

METADATA_PICTURE_ROUND = "picture_round"


@dataclass(frozen=True)
class PictureRound:
    """One round of drawing that a person asked for."""

    round_id: str
    slides: frozenset[int]

    @classmethod
    def of(cls, slides: Iterable[int]) -> PictureRound:
        """A new round for ``slides``."""
        return cls(uuid4().hex, frozenset(slides))

    def still_draws(self, slide: int, metadata: Mapping[str, object]) -> bool:
        """Whether this round still has to draw the picture of ``slide``."""
        done = metadata.get(METADATA_PICTURE_ROUND) == self.round_id
        return slide in self.slides and not done

    def mark_drawn(self, metadata: MutableMapping[str, object]) -> None:
        """Note at a slide that this round drew its picture."""
        metadata[METADATA_PICTURE_ROUND] = self.round_id


__all__ = ["METADATA_PICTURE_ROUND", "PictureRound"]
