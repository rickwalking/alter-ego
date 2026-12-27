"""Names shared by the LinkedIn module."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum

LINKEDIN_VERSION = "202611"
"""The version of LinkedIn's API. Each one works for about a year."""

AUTHORIZE_URL = "https://www.linkedin.com/oauth/v2/authorization"
GRANT_URL = "https://www.linkedin.com/oauth/v2/accessToken"
MEMBER_URL = "https://api.linkedin.com/v2/userinfo"
DOCUMENTS_URL = "https://api.linkedin.com/rest/documents"
POSTS_URL = "https://api.linkedin.com/rest/posts"
UPLOAD_HOST = "linkedin.com"
RETURN_PATH = "/connect/linkedin"

SCOPE_POST = "w_member_social"
SCOPES = ("openid", "profile", SCOPE_POST)

TEXT_MAX_CHARS = 3000
TITLE_MAX_CHARS = 100
PDF_MAX_BYTES = 100 * 1024 * 1024
NAME_MAX_CHARS = 200

STATE_LIFETIME = timedelta(minutes=10)
CLAIM_LIFETIME = timedelta(minutes=15)
FURTHEST_SCHEDULE = timedelta(days=30)
WARN_BEFORE_END = timedelta(days=10)

LINKEDIN_TAG = "linkedin"
PATH_CAROUSEL_LINKEDIN = "/carousels/{project_id}/publish/linkedin"
PATH_CONNECTION = "/carousels/linkedin/connection"
PATH_CONNECTION_START = "/carousels/linkedin/connection/start"


class PostLanguage(StrEnum):
    """The language of the text and of the document."""

    PT = "pt"
    EN = "en"


class PostState(StrEnum):
    """Where the post of one carousel in one language is."""

    NONE = "none"
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"
    UNKNOWN = "unknown"
    """LinkedIn's answer got lost: a person looks there before trying again."""


class Problem(StrEnum):
    """Why something of LinkedIn did not happen."""

    NOT_SET_UP = "not_set_up"
    NOT_CONNECTED = "not_connected"
    CONNECTION_ENDED = "connection_ended"
    CONNECTION_ENDS_BEFORE = "connection_ends_before"
    STATE_INVALID = "state_invalid"
    PERMISSION_MISSING = "permission_missing"
    NOT_APPROVED = "not_approved"
    NOT_READY = "not_ready"
    MAY_NOT_PUBLISH = "may_not_publish"
    TEXT_MISSING = "text_missing"
    TEXT_TOO_LONG = "text_too_long"
    TEXT_NOT_SAVED = "text_not_saved"
    PDF_MISSING = "pdf_missing"
    TIME_PAST = "time_past"
    TIME_TOO_FAR = "time_too_far"
    ALREADY_SENT = "already_sent"
    NOT_SCHEDULED = "not_scheduled"
    LOOK_FIRST = "look_first"
    TOO_MANY = "too_many"
    REFUSED = "refused"
    UNREACHABLE = "unreachable"
    DOCUMENT_FAILED = "document_failed"
    INTERRUPTED = "interrupted"


LOG_PUBLISHED = "linkedin_published"
LOG_FAILED = "linkedin_publish_failed"
LOG_UNKNOWN = "linkedin_answer_lost"
LOG_CRASHED = "linkedin_sender_crashed"
LOG_REFUSED = "linkedin_refused"
