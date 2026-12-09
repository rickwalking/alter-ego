"""Constants for scheduling an Instagram publish from the dashboard publish page.

- A carousel with an autopilot run is scheduled through the run, with ``site_*``
  reasons so the Telegram card can say the change came from the site. The card's
  "when" label travels in the transition detail.
- A carousel without a run gets one row in ``autopilot_site_publish_schedules``; the
  worker's site sweep publishes it through the manual publish path when due.
- The status codes are the API's 409 details.
"""

from __future__ import annotations

TABLE_SITE_PUBLISH_SCHEDULES = "autopilot_site_publish_schedules"
INDEX_SITE_SCHEDULES_AT = "ix_autopilot_site_publish_schedules_scheduled_at"
FK_SITE_SCHEDULE_PROJECT = "fk_autopilot_site_publish_schedules_carousel_project"

REASON_SITE_SCHEDULED = "site_scheduled"
REASON_SITE_RESCHEDULED = "site_rescheduled"
REASON_SITE_UNSCHEDULED = "site_unscheduled"

STATUS_SCHEDULED = "scheduled"
STATUS_UNSCHEDULED = "unscheduled"
STATUS_TIME_PAST = "schedule_time_past"
STATUS_TIME_TOO_FAR = "schedule_time_too_far"
STATUS_NOT_ALLOWED = "schedule_not_allowed"
STATUS_NOT_SCHEDULED = "not_scheduled"
STATUS_APPROVE_REFUSED = "final_review_approve_refused"

LOG_SITE_SCHEDULE_DUE = "autopilot_site_schedule_due"
LOG_SITE_SCHEDULE_EXPIRED = "autopilot_site_schedule_expired"
LOG_SITE_SCHEDULE_REFUSED = "autopilot_site_schedule_refused"
LOG_SITE_SCHEDULE_PUBLISHED = "autopilot_site_schedule_published"

KIND_SITE_SCHEDULED = "site_scheduled"
KIND_SITE_UNSCHEDULED = "site_unscheduled"
TEXT_SITE_SCHEDULED = "\U0001f5d3 Agendado pelo site para {when}."
TEXT_SITE_UNSCHEDULED = "Agendamento cancelado pelo site. A revisão continua aberta."
