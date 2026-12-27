"""Public facade of the slide editor bounded context."""

from __future__ import annotations

from rag_backend.modules.slide_editor.application.checks import (
    SlideLimits,
    refuse_held,
    refuse_unfinished,
    slide_issues,
    text_limits,
)
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drafts import OpenDraft, SlideDrafts
from rag_backend.modules.slide_editor.application.drawing import (
    Drawing,
    Painter,
    drawing_file,
)
from rag_backend.modules.slide_editor.application.pictures import (
    KeptPicture,
    carousel_pictures,
    keep_picture,
    picture_file,
    refuse_gone_pictures,
    small_picture,
)
from rag_backend.modules.slide_editor.application.reword import (
    Rewording,
    RewordRequest,
    Suggestion,
    Writer,
    WriterTask,
    WriterUnavailableError,
    start_rewording,
)
from rag_backend.modules.slide_editor.application.work import (
    accept,
    changed_slides,
    newly_approved,
    placed_on,
)
from rag_backend.modules.slide_editor.bootstrap import (
    overflowing,
    slide_drafts,
    unreadable,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_NOTHING_TO_FINISH,
    CODE_PICTURE_GONE,
    CODE_PICTURES_STARTED,
    CODE_SLIDES_NOT_APPROVED,
    CODE_TEXT_TOO_LARGE,
    CODE_TEXT_UNREADABLE,
    CODE_VOICE_TOO_LOW,
    CODE_WAITING_FOR_PICTURES,
    CODE_WRITER_UNAVAILABLE,
    FEEDBACK_MAX_CHARS,
    MAX_TEXTS_PER_LANGUAGE,
    TEXT_MAX_CHARS,
    EditorStage,
    PictureState,
    VersionKind,
    Wish,
)
from rag_backend.modules.slide_editor.domain.models import (
    DraftChangedError,
    DraftToken,
    DraftVersion,
    EditorRefusalError,
    SlideIssue,
    SlidesHeldError,
    SlideWork,
)
from rag_backend.modules.slide_editor.domain.selection import Selection
from rag_backend.modules.slide_editor.infrastructure.draft_rows import hold_carousel
from rag_backend.modules.slide_editor.infrastructure.model_writer import (
    ModelWriter,
    WriterBrief,
)

__all__ = [
    "CODE_NOTHING_TO_FINISH",
    "CODE_PICTURES_STARTED",
    "CODE_PICTURE_GONE",
    "CODE_SLIDES_NOT_APPROVED",
    "CODE_TEXT_TOO_LARGE",
    "CODE_TEXT_UNREADABLE",
    "CODE_VOICE_TOO_LOW",
    "CODE_WAITING_FOR_PICTURES",
    "CODE_WRITER_UNAVAILABLE",
    "FEEDBACK_MAX_CHARS",
    "MAX_TEXTS_PER_LANGUAGE",
    "TEXT_MAX_CHARS",
    "CarouselSource",
    "DraftChangedError",
    "DraftToken",
    "DraftVersion",
    "Drawing",
    "EditorDeck",
    "EditorRefusalError",
    "EditorStage",
    "KeptPicture",
    "ModelWriter",
    "OpenDraft",
    "Painter",
    "PictureState",
    "RewordRequest",
    "Rewording",
    "Selection",
    "SlideDrafts",
    "SlideIssue",
    "SlideLimits",
    "SlideWork",
    "SlidesHeldError",
    "Suggestion",
    "VersionKind",
    "Wish",
    "Writer",
    "WriterBrief",
    "WriterTask",
    "WriterUnavailableError",
    "accept",
    "carousel_pictures",
    "changed_slides",
    "drawing_file",
    "hold_carousel",
    "keep_picture",
    "newly_approved",
    "open_deck",
    "overflowing",
    "picture_file",
    "placed_on",
    "refuse_gone_pictures",
    "refuse_held",
    "refuse_unfinished",
    "slide_drafts",
    "slide_issues",
    "small_picture",
    "start_rewording",
    "text_limits",
    "unreadable",
]
