"""The one error every business profile problem raises."""

from __future__ import annotations


class BusinessProfileError(ValueError):
    """A profile cannot be used; names the file and the field, never the value."""

    def __init__(self, source: str, field: str, reason: str) -> None:
        super().__init__(f"{source}: {field}: {reason}")
        self.source = source
        self.field = field
        self.reason = reason


__all__ = ["BusinessProfileError"]
