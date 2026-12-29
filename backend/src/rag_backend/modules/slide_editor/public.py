"""Public facade of the slide editor bounded context."""

from __future__ import annotations

from rag_backend.modules.slide_editor.application.checks import (
    SlideLimits,
    refuse_held,
    refuse_unfinished,
    slide_issues,
    text_limits,
)
from rag_backend.modules.slide_editor.application.closing import (
    following_signature,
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
from rag_backend.modules.slide_editor.application.own_phrases import (
    banned_in_own_words,
)
from rag_backend.modules.slide_editor.application.photos import (
    FoundPhotos,
    PhotoLibrary,
    fetch_photo,
)
from rag_backend.modules.slide_editor.application.picture_requests import (
    PictureRun,
    SlideDesigner,
    SlidePictures,
    newest_by_slide,
    pictures_left,
)
from rag_backend.modules.slide_editor.application.picture_source import (
    ShownPicture,
    refuse_without_pictures,
    shown_picture,
    slide_wish,
)
from rag_backend.modules.slide_editor.application.pictures import (
    KeptPicture,
    NewPicture,
    carousel_pictures,
    credit_of,
    keep_picture,
    picture_file,
    refuse_gone_pictures,
    small_picture,
    with_credits,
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
    look_with_added,
    newly_approved,
    placed_on,
)
from rag_backend.modules.slide_editor.bootstrap import (
    hidden_texts,
    overflowing,
    photo_library,
    picture_log,
    slide_drafts,
    slide_pictures,
    start_picture,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_NOTHING_TO_FINISH,
    CODE_PHOTO_NOT_FREE,
    CODE_PHOTOS_UNREACHABLE,
    CODE_PICTURE_GONE,
    CODE_PICTURES_STARTED,
    CODE_RIGHTS_NOT_CONFIRMED,
    CODE_SLIDES_NOT_APPROVED,
    CODE_TEXT_IN_THE_WAY,
    CODE_TEXT_TOO_LARGE,
    CODE_TEXT_UNREADABLE,
    CODE_UNKNOWN_TEXT,
    CODE_VOICE_TOO_LOW,
    CODE_WAITING_FOR_PICTURES,
    CODE_WRITER_UNAVAILABLE,
    FEEDBACK_MAX_CHARS,
    MAX_LIST_POINTS,
    MAX_TEXTS_PER_LANGUAGE,
    PICTURE_ENOUGH,
    PICTURE_WISH_MAX_CHARS,
    PICTURE_WISH_MIN_CHARS,
    TEXT_MAX_CHARS,
    EditorStage,
    PictureMode,
    PictureState,
    RequestState,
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
from rag_backend.modules.slide_editor.domain.picture_request import PictureRequest
from rag_backend.modules.slide_editor.domain.selection import Selection
from rag_backend.modules.slide_editor.infrastructure.draft_rows import hold_carousel
from rag_backend.modules.slide_editor.infrastructure.model_writer import (
    ModelWriter,
    WriterBrief,
)
from rag_backend.modules.slide_editor.infrastructure.open_edits import has_open_edits
from rag_backend.modules.slide_editor.infrastructure.picture_designer import (
    ModelDesigner,
)
from rag_backend.modules.slide_editor.infrastructure.picture_rows import (
    picture_being_changed,
)

__all__ = [
    "CODE_NOTHING_TO_FINISH",
    "CODE_PHOTOS_UNREACHABLE",
    "CODE_PHOTO_NOT_FREE",
    "CODE_PICTURES_STARTED",
    "CODE_PICTURE_GONE",
    "CODE_RIGHTS_NOT_CONFIRMED",
    "CODE_SLIDES_NOT_APPROVED",
    "CODE_TEXT_IN_THE_WAY",
    "CODE_TEXT_TOO_LARGE",
    "CODE_TEXT_UNREADABLE",
    "CODE_UNKNOWN_TEXT",
    "CODE_VOICE_TOO_LOW",
    "CODE_WAITING_FOR_PICTURES",
    "CODE_WRITER_UNAVAILABLE",
    "FEEDBACK_MAX_CHARS",
    "MAX_LIST_POINTS",
    "MAX_TEXTS_PER_LANGUAGE",
    "PICTURE_ENOUGH",
    "PICTURE_WISH_MAX_CHARS",
    "PICTURE_WISH_MIN_CHARS",
    "TEXT_MAX_CHARS",
    "CarouselSource",
    "DraftChangedError",
    "DraftToken",
    "DraftVersion",
    "Drawing",
    "EditorDeck",
    "EditorRefusalError",
    "EditorStage",
    "FoundPhotos",
    "KeptPicture",
    "ModelDesigner",
    "ModelWriter",
    "NewPicture",
    "OpenDraft",
    "Painter",
    "PhotoLibrary",
    "PictureMode",
    "PictureRequest",
    "PictureRun",
    "PictureState",
    "RequestState",
    "RewordRequest",
    "Rewording",
    "Selection",
    "ShownPicture",
    "SlideDesigner",
    "SlideDrafts",
    "SlideIssue",
    "SlideLimits",
    "SlidePictures",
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
    "banned_in_own_words",
    "carousel_pictures",
    "changed_slides",
    "credit_of",
    "drawing_file",
    "fetch_photo",
    "following_signature",
    "has_open_edits",
    "hidden_texts",
    "hold_carousel",
    "keep_picture",
    "look_with_added",
    "newest_by_slide",
    "newly_approved",
    "open_deck",
    "overflowing",
    "photo_library",
    "picture_being_changed",
    "picture_file",
    "picture_log",
    "pictures_left",
    "placed_on",
    "refuse_gone_pictures",
    "refuse_held",
    "refuse_unfinished",
    "refuse_without_pictures",
    "shown_picture",
    "slide_drafts",
    "slide_issues",
    "slide_pictures",
    "slide_wish",
    "small_picture",
    "start_picture",
    "start_rewording",
    "text_limits",
    "with_credits",
]
