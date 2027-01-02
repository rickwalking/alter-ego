"""Request and response bodies of asking the writer for other words."""

from __future__ import annotations

from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from rag_backend.api.schemas.slide_editor import (
    DraftTokenBody,
    Language,
    SlideText,
    TextPath,
)
from rag_backend.modules.slide_editor.public import (
    FEEDBACK_MAX_CHARS,
    TEXT_MAX_CHARS,
    RewordRequest,
    Selection,
    Suggestion,
    Wish,
)

_ERR_FEEDBACK = "feedback_only_with_other"
_ERR_ORDER = "end_before_start"
Feedback = Annotated[
    str, StringConstraints(max_length=FEEDBACK_MAX_CHARS, strip_whitespace=True)
]
Place = Annotated[int, Field(ge=0, le=TEXT_MAX_CHARS)]


class SelectionBody(BaseModel):
    """The words to change, by their characters (Unicode code points) in the text.

    ``words`` is what stands there, so a text that changed meanwhile is noticed.
    """

    model_config = ConfigDict(extra="forbid")

    start: Place
    end: Place
    words: SlideText

    @model_validator(mode="after")
    def _in_order(self) -> Self:
        if self.end < self.start:
            raise ValueError(_ERR_ORDER)
        return self


class RewordSlideRequest(DraftTokenBody):
    """What to change and how; ``feedback`` is given with ``other`` and only then."""

    slide_index: int
    language: Language
    path: TextPath
    selection: SelectionBody
    wish: Wish
    feedback: Feedback = ""

    @model_validator(mode="after")
    def _says_what(self) -> Self:
        if bool(self.feedback) != (self.wish is Wish.OTHER):
            raise ValueError(_ERR_FEEDBACK)
        return self

    def to_request(self, fixed: frozenset[str] = frozenset()) -> RewordRequest:
        """The request in the editor's own terms; ``fixed`` languages do not change."""
        chosen = self.selection
        return RewordRequest(
            slide_index=self.slide_index,
            language=self.language,
            path=self.path,
            selection=Selection(chosen.start, chosen.end, chosen.words),
            wish=self.wish,
            feedback=self.feedback,
            fixed=fixed,
        )


class OtherLanguageSuggestion(BaseModel):
    """The same change in the whole text of the other language."""

    language: Language
    before: str
    after: str
    text: str


class SlideSuggestionResponse(BaseModel):
    """Other words for a place; nothing is saved.

    ``before`` and ``after`` show bold between two asterisks. ``text`` is the whole
    text with the new words, to be saved like any edit when they are accepted. ``other``
    is to be saved with it, and null when the other language stays as it is.
    """

    before: str
    after: str
    text: str
    other: OtherLanguageSuggestion | None = None

    @classmethod
    def of(cls, suggestion: Suggestion) -> Self:
        """The response for ``suggestion``."""
        return cls.model_validate(suggestion, from_attributes=True)


__all__ = [
    "OtherLanguageSuggestion",
    "RewordSlideRequest",
    "SelectionBody",
    "SlideSuggestionResponse",
]
