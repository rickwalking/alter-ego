"""The written scene of an automatic slide-1 cover."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class CoverScene:
    """The choices of one scene and its full brief (``prompt``)."""

    location: str
    wardrobe: str
    pose: str
    angle: str
    light: str
    prompt: str

    def direction(self) -> str:
        """The direction sent to the image model.

        The brief may leave a choice out, so clothes, pose, place and light are
        always named after it.
        """
        return "\n".join((
            self.prompt,
            f"Clothes: {self.wardrobe}",
            f"Pose: {self.pose}",
            f"Place: {self.location}",
            f"Light: {self.light}",
        ))


__all__ = ["CoverScene"]
