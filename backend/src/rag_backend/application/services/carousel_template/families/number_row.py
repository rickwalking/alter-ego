"""A number of a slide of numbers, set at its size, with what it counts."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.contract import Point
from rag_backend.application.services.carousel_template.families.type_fit import SetText


@dataclass(frozen=True)
class NumberRow:
    """A number, what it counts and a detail, each at its size."""

    point: Point
    value: SetText
    label: SetText
    detail: SetText

    @property
    def fits(self) -> bool:
        return self.value.fits and self.label.fits and self.detail.fits


__all__ = ["NumberRow"]
