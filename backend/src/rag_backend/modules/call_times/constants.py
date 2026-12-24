"""Constants of the open call times."""

from __future__ import annotations

from typing import Final

SCHEDULER_SCHEME: Final = "https"
SCHEDULER_HOST: Final = "cal.com"
SERVICE_PARAM: Final = "service"
SERVICE_UNSURE: Final = "unsure"

SLOTS_URL: Final = "https://api.cal.com/v2/slots"
SLOTS_VERSION_HEADER: Final = "cal-api-version"
SLOTS_VERSION: Final = "2024-09-04"
PARAM_EVENT: Final = "eventTypeSlug"
PARAM_USER: Final = "username"
PARAM_START: Final = "start"
PARAM_END: Final = "end"

DAYS_AHEAD: Final = 14
MAX_TIMES: Final = 100
TIMEOUT_SECONDS: Final = 4.0
CACHE_SECONDS: Final = 60.0

LOG_LOOKUP_FAILED: Final = "call_times_lookup_failed"

TOOL_NAME: Final = "show_call_times"
TOOL_DESCRIPTION: Final = (
    "Show the visitor the open times for a call, as links under your answer. Use it "
    "when they want a call, ask for a time, ask when you are free, or ask you to "
    "book. It books nothing, and you never get to see the times. `service` is what "
    "the call is about, one of: {services}."
)
RESULT_SHOWN: Final = (
    "The open times are now shown to the visitor under your answer, as links to the "
    "form on Cal.com. You can't see them, so don't write, guess, confirm or rule out "
    "any day or time. Nothing is booked until the visitor confirms it on Cal.com."
)
RESULT_NONE: Final = (
    "There are no times to show. Don't name any day or time and don't say why. "
    "Give the visitor the link to the booking page instead."
)
