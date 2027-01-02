"""Names shared by the company channels module."""

from __future__ import annotations

from datetime import timedelta

CHANNEL_INSTAGRAM = "instagram"
"""The only channel that is built. Another one is a new value, not a new table."""

APP_STATE_WORKFLOW_STATES = "company_workflow_states"
COMPANY_CHANNELS_TAG = "company-channels"
PATH_CONNECTION = "/business-profile/instagram"
PATH_CONNECTION_CHECK = "/business-profile/instagram/check"
PATH_CONNECTION_AUTOMATIC = "/business-profile/instagram/automatic"
PATH_PUBLICATION = "/carousels/{project_id}/company-instagram"
PATH_INSURER_APPROVAL = PATH_PUBLICATION + "/insurer-approval"
PATH_INSURER_PROOF = PATH_INSURER_APPROVAL + "/{approval_id}/proof"
PATH_PICTURES = "/publication-pictures"
PATH_PICTURE = PATH_PICTURES + "/{key}/{name}"
PICTURE_ADDRESS = "{base}/api" + PATH_PICTURES + "/{key}/slide_{number}.jpg"
SLIDE_FILE = "slide_{number}.jpg"
APPROVAL_TIMEZONE = "America/Sao_Paulo"
PICTURE_NAME = r"^slide_\d{1,2}\.jpg$"
RATE_LIMIT_CHECK = "10/minute"
RATE_LIMIT_PUBLICATION = "30/minute"
RATE_LIMIT_APPROVAL = "10/minute"

MOST_PROOF_BYTES = 5 * 1024 * 1024
"""The proxy in front takes 6 MB, which leaves room for the rest of the form."""
CONTENT_CHARS = 64
PROOF_NAME_CHARS = 100
MOST_APPROVALS = 10
"""For one carousel, those taken back included: every one keeps its file."""

STATE_WAITING = "waiting"
STATE_PUBLISHING = "publishing"
STATE_PUBLISHED = "published"
STATE_FAILED = "failed"
STATE_LEFT_OUT = "left_out"
"""Approved before automatic publishing was turned on: a person may still publish it."""
ORIGIN_PERSON = "person"
ORIGIN_AUTOMATIC = "automatic"

STARTS_WITH = "IG"
TOKEN_SHORTEST = 40
TOKEN_LONGEST = 2000
TOKEN_LIFETIME = timedelta(days=60)
FIRST_RENEWAL_AFTER = timedelta(days=2)
"""A token is renewed only when it is a day old, and the first renewal says its end."""
RENEWAL_EVERY = timedelta(days=30)
RENEWAL_BEFORE_END = timedelta(days=10)
RENEWAL_RETRY = timedelta(hours=23)

ATTEMPTS = 3
RETRY_AFTER = (timedelta(minutes=2), timedelta(minutes=10))
ATTEMPT_LIFETIME = timedelta(minutes=20)
CLAIM_LIFETIME = timedelta(minutes=30)
"""Longer than an attempt may take; after it the one who made the post is gone."""
PICTURES_LIFETIME = timedelta(hours=1)
PICTURES_KEY_BYTES = 32
POSTS_PER_TICK = 5
FURTHEST_SCHEDULE = timedelta(days=30)
TICK_SECONDS = 20

ERR_KIND_UNKNOWN = "instagram_token_of_another_kind"
ERR_ACCESS_ENDED = "instagram_token_expired_or_invalid"
ERR_PERMISSION = "instagram_permission_missing"
ERR_PERSONAL_ACCOUNT = "instagram_account_is_personal"
ERR_SILENT = "instagram_not_answering"
ERR_REFUSED = "instagram_refused"
ERR_ACCOUNT_CHANGED = "instagram_account_is_not_the_one_shown"
ERR_ACCOUNT_OF_OWNER = "instagram_account_of_another_studio"
ERR_CHANNELS_OFF = "company_channels_not_available"
ERR_NOT_CONNECTED = "instagram_not_connected"
ERR_NOT_FOUND = "Carousel project not found"
ERR_NOT_APPROVED = "carousel_not_approved"
ERR_FILES_NOT_READY = "carousel_files_not_ready"
ERR_NO_CAPTION = "carousel_without_caption"
ERR_SLIDE_COUNT = "instagram_slide_count"
ERR_ALREADY_PUBLISHED = "already_published"
ERR_BEING_PUBLISHED = "being_published"
ERR_NOTHING_WAITS = "nothing_waits_to_be_published"
ERR_TIME_PAST = "publish_time_past"
ERR_TIME_TOO_FAR = "publish_time_too_far"
ERR_DAILY_LIMIT = "instagram_daily_limit"
ERR_PICTURES_REFUSED = "instagram_refused_the_pictures"
ERR_PERHAPS_PUBLISHED = "perhaps_published"
ERR_TEXTS_REFUSED = "company_claims_refused"
ERR_INSURER_APPROVAL = "insurer_approval_missing"
ERR_APPROVAL_OUTDATED = "insurer_approval_outdated"
ERR_OTHER_CONTENT = "insurer_approval_of_other_content"
ERR_APPROVAL_DATE = "insurer_approval_date_in_future"
ERR_PROOF_MISSING = "insurer_proof_missing"
ERR_PROOF_TOO_LARGE = "insurer_proof_too_large"
ERR_PROOF_KIND = "insurer_proof_of_another_kind"
ERR_PROOF_GONE = "insurer_proof_unreadable"
ERR_TOO_MANY_APPROVALS = "insurer_approval_too_many"
ERR_NO_APPROVAL_NEEDED = "insurer_approval_not_needed"
ERR_COMPANY_CLOSED = "company_closed"
ERR_NOT_A_COMPANY = "only_a_company_connects_a_channel"
LOG_CHECK_FAILED = "company_claims_check_failed"
LOG_STEP_FAILED = "company_channels_step_failed"
LOG_POST_FAILED = "company_publication_failed"
LOG_RENEWAL_FAILED = "company_token_renewal_failed"
