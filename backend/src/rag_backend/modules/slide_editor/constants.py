"""Names and limits of the slide editor."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum


class VersionKind(StrEnum):
    """Why a version of the draft was kept."""

    START = "start"
    EDIT = "edit"
    FINISH = "finish"


class EditorStage(StrEnum):
    """What can be done with the slides now."""

    REVIEW = "review"
    PICTURES = "pictures"
    FINISHED = "finished"


class PictureState(StrEnum):
    """Where the pictures of the slides are, before the final review."""

    ASKED = "asked"
    HELD = "held"
    STARTING = "starting"
    MAKING = "making"
    READY = "ready"
    FAILED = "failed"


class Wish(StrEnum):
    """What a person asks of the writer; ``OTHER`` is in their own words."""

    SHORTER = "shorter"
    SIMPLER = "simpler"
    MORE_DIRECT = "more_direct"
    OTHER = "other"


class RequestState(StrEnum):
    """Where a picture is that a person asked for on one slide."""

    READING = "reading"
    DRAWING = "drawing"
    READY = "ready"
    QUESTION = "question"
    FAILED = "failed"


class PictureMode(StrEnum):
    """A picture drawn anew, or the present one with a change."""

    NEW = "new"
    EDIT = "edit"


OPEN_REQUESTS = frozenset({RequestState.READING, RequestState.DRAWING})

MAX_VERSIONS = 50
"""The newest versions kept for one carousel."""

SAME_VERSION_WINDOW = timedelta(minutes=5)
"""Saves of one person this close together are one version."""

TEXT_MAX_CHARS = 4000
MAX_TEXTS_PER_LANGUAGE = 60

DRAWN_POINTS = 4
"""How many points of a list a template draws."""
MAX_LIST_POINTS = 6
"""More than any template draws; an older list may hold one or two it does not."""

PICTURE_ENOUGH = (2160, 2700)
"""A slide in the size of the large files; a bigger picture shows nothing more."""

CODE_PHOTOS_UNREACHABLE = "photos_unreachable"
CODE_PHOTOS_USED_UP = "photos_used_up"
"""A library takes no more searches for now."""
CODE_PHOTO_NOT_FREE = "photo_not_free"
CODE_RIGHTS_NOT_CONFIRMED = "rights_not_confirmed"

FEEDBACK_MAX_CHARS = 500

REWORD_ATTEMPTS = 3
"""How many answers of the writer are checked before giving up."""

REWORD_MODEL_SECONDS = 25.0
"""How long one model may take before it is given up."""

REWORD_PATIENCE_SECONDS = 8.0
"""How long the first model is alone; after that the second one is asked as well."""

REWORD_TOTAL_SECONDS = 90.0

LANGUAGE_NAMES = {"pt": "Brazilian Portuguese", "en": "English"}
"""What the languages of a carousel are called in a prompt."""

PICTURE_WISH_MIN_CHARS = 3
PICTURE_WISH_MAX_CHARS = 600

PICTURES_PER_CAROUSEL = 20
"""How many asked pictures one carousel gets; questions and failures are free."""

PICTURE_ATTEMPTS_PER_CAROUSEL = 60
"""How many requests of any end one carousel takes."""

OPEN_PICTURES_PER_CAROUSEL = 3
"""How many slides may wait for a picture at once; they are drawn one by one."""

PICTURE_BEAT_SECONDS = 30.0
PICTURE_SILENCE = timedelta(minutes=2)
"""A request without a sign of life for this long was lost with its server."""

PICTURE_TOTAL_SECONDS = 1800.0

PROBLEM_NOT_READ = "wish_not_read"
PROBLEM_NOT_DRAWN = "not_drawn"
PROBLEM_INTERRUPTED = "interrupted"
PROBLEM_NOT_OURS = "picture_not_drawn_here"

CODE_PICTURE_UNDER_WAY = "picture_under_way"
CODE_DRAWS_ITS_OWN = "template_draws_its_own"
CODE_TOO_MANY_PICTURES = "too_many_pictures_waiting"
CODE_NO_PICTURES_LEFT = "no_pictures_left"
CODE_TEXT_TOO_LARGE = "text_too_large_for_slide"
CODE_TEXT_UNREADABLE = "text_unreadable"
CODE_TEXT_IN_THE_WAY = "text_in_the_way"
CODE_SLIDE_LOCKED = "slide_locked"
CODE_SLIDES_HELD = "slides_held"
CODE_SLIDES_NOT_APPROVED = "slides_not_approved"
CODE_SLIDES_NOT_READY = "slides_not_ready"
CODE_WAITING_FOR_PICTURES = "waiting_for_pictures"
CODE_PICTURE_GONE = "picture_gone"
CODE_PICTURES_STARTED = "pictures_already_started"
CODE_VOICE_TOO_LOW = "voice_score_too_low"
CODE_NOTHING_TO_FINISH = "nothing_to_finish"
CODE_UNKNOWN_TEXT = "unknown_text"
CODE_POINT_EMPTY = "point_empty"
CODE_BANNED_PHRASE = "own_banned_phrase"
CODE_LINE_EMPTY = "closing_line_empty"
CODE_SOURCE_EMPTY = "source_line_empty"
CODE_SOURCE_TOO_LONG = "source_line_too_long"
CODE_TOO_MANY_POINTS = "too_many_points"
CODE_LABEL_TOO_LONG = "label_too_long"
CODE_PHOTO_MISSING = "slide_photo_missing"
CODE_NAME_MISSING = "signature_name_missing"
CODE_HANDLE_MISSING = "signature_handle_missing"
CODE_WORDS_CHANGED = "words_changed"
CODE_NO_WORDS = "no_words_selected"
CODE_NO_SUGGESTION = "no_suggestion"
CODE_WRITER_UNAVAILABLE = "writer_unavailable"

__all__ = [
    "CODE_BANNED_PHRASE",
    "CODE_DRAWS_ITS_OWN",
    "CODE_HANDLE_MISSING",
    "CODE_LABEL_TOO_LONG",
    "CODE_LINE_EMPTY",
    "CODE_NAME_MISSING",
    "CODE_NOTHING_TO_FINISH",
    "CODE_NO_PICTURES_LEFT",
    "CODE_NO_SUGGESTION",
    "CODE_NO_WORDS",
    "CODE_PHOTOS_UNREACHABLE",
    "CODE_PHOTOS_USED_UP",
    "CODE_PHOTO_MISSING",
    "CODE_PHOTO_NOT_FREE",
    "CODE_PICTURES_STARTED",
    "CODE_PICTURE_GONE",
    "CODE_PICTURE_UNDER_WAY",
    "CODE_POINT_EMPTY",
    "CODE_RIGHTS_NOT_CONFIRMED",
    "CODE_SLIDES_HELD",
    "CODE_SLIDES_NOT_APPROVED",
    "CODE_SLIDES_NOT_READY",
    "CODE_SLIDE_LOCKED",
    "CODE_SOURCE_EMPTY",
    "CODE_SOURCE_TOO_LONG",
    "CODE_TEXT_IN_THE_WAY",
    "CODE_TEXT_TOO_LARGE",
    "CODE_TEXT_UNREADABLE",
    "CODE_TOO_MANY_PICTURES",
    "CODE_TOO_MANY_POINTS",
    "CODE_UNKNOWN_TEXT",
    "CODE_VOICE_TOO_LOW",
    "CODE_WAITING_FOR_PICTURES",
    "CODE_WORDS_CHANGED",
    "CODE_WRITER_UNAVAILABLE",
    "DRAWN_POINTS",
    "FEEDBACK_MAX_CHARS",
    "LANGUAGE_NAMES",
    "MAX_LIST_POINTS",
    "MAX_TEXTS_PER_LANGUAGE",
    "MAX_VERSIONS",
    "OPEN_PICTURES_PER_CAROUSEL",
    "OPEN_REQUESTS",
    "PICTURES_PER_CAROUSEL",
    "PICTURE_ATTEMPTS_PER_CAROUSEL",
    "PICTURE_BEAT_SECONDS",
    "PICTURE_ENOUGH",
    "PICTURE_SILENCE",
    "PICTURE_TOTAL_SECONDS",
    "PICTURE_WISH_MAX_CHARS",
    "PICTURE_WISH_MIN_CHARS",
    "PROBLEM_INTERRUPTED",
    "PROBLEM_NOT_DRAWN",
    "PROBLEM_NOT_OURS",
    "PROBLEM_NOT_READ",
    "REWORD_ATTEMPTS",
    "REWORD_MODEL_SECONDS",
    "REWORD_PATIENCE_SECONDS",
    "REWORD_TOTAL_SECONDS",
    "SAME_VERSION_WINDOW",
    "TEXT_MAX_CHARS",
    "EditorStage",
    "PictureMode",
    "PictureState",
    "RequestState",
    "VersionKind",
    "Wish",
]
