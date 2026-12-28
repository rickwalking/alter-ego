"""Rate limit constants for API endpoints.

- ``RATE_LIMIT_PALETTE_WRITE`` throttles palette create/edit/archive to curb
  catalog spam and AUTO-keyword poisoning.
- ``RATE_LIMIT_PUBLIC_BLOG_READ`` is the committed abuse ceiling for public
  unauthenticated blog reads; distributed scraping is left to a WAF.
- ``RATE_LIMIT_AUTOPILOT`` is one shared per-IP bucket for ``/api/autopilot/*``.
- ``RATE_LIMIT_AUTOPILOT_ASSETS`` gives ``POST /api/autopilot/assets`` its own
  bucket, so a run that uploads several covers never starves ``/signals`` or
  ``/topics``.
- ``RATE_LIMIT_PALETTE_GENERATE`` caps the paid "create a palette with AI" call,
  per user: the route's dependency records the user id on the request state
  under ``RATE_LIMIT_USER_STATE`` and the limit keys on it.
- ``RATE_LIMIT_COVER_GENERATE`` caps starting a Grok cover generation, per user
  the same way (the caps per carousel and per month are enforced in the service).
- ``RATE_LIMIT_COVER_PROMPT_IDEAS`` caps the paid "Mais ideias" cover-photo prompt
  call, per user the same way.
- ``RATE_LIMIT_SLIDE_PICTURE`` caps asking for another picture on a slide, per user.
- ``RATE_LIMIT_PICTURES`` is the ceiling for picture files, per address: a review page
  loads every slide small and the open one large, and an office shares one address.
- ``RATE_LIMIT_SLIDE_REWORD`` caps asking the writer for other words on a slide, per
  user the same way.
"""

RATE_LIMIT_AI_ENDPOINTS = "10/minute"
RATE_LIMIT_SSE_STREAM = "30/minute"
RATE_LIMIT_WORKFLOW_ENDPOINTS = "60/minute"
RATE_LIMIT_CAROUSEL_PUBLISH = "20/minute"
RATE_LIMIT_ADMIN_MIGRATION = "2/minute"
RATE_LIMIT_PALETTE_WRITE = "10/minute"
RATE_LIMIT_PALETTE_GENERATE = "5/minute"
RATE_LIMIT_COVER_GENERATE = "5/minute"
RATE_LIMIT_COVER_PROMPT_IDEAS = "10/minute"
RATE_LIMIT_SLIDE_REWORD = "10/minute"
RATE_LIMIT_SLIDE_PICTURE = "10/minute"
RATE_LIMIT_PICTURES = "300/minute"
RATE_LIMIT_PUBLIC_BLOG_READ = "120/minute"
RATE_LIMIT_AUTOPILOT = "10/minute"
RATE_LIMIT_AUTOPILOT_ASSETS = "30/minute"
RATE_LIMIT_AUTOPILOT_BOOST = "5/hour"
RATE_LIMIT_USER_STATE = "rate_limit_user_id"
RATE_LIMIT_USER_KEY_PREFIX = "user:"

__all__ = [
    "RATE_LIMIT_ADMIN_MIGRATION",
    "RATE_LIMIT_AI_ENDPOINTS",
    "RATE_LIMIT_AUTOPILOT",
    "RATE_LIMIT_AUTOPILOT_ASSETS",
    "RATE_LIMIT_AUTOPILOT_BOOST",
    "RATE_LIMIT_CAROUSEL_PUBLISH",
    "RATE_LIMIT_COVER_GENERATE",
    "RATE_LIMIT_COVER_PROMPT_IDEAS",
    "RATE_LIMIT_PALETTE_GENERATE",
    "RATE_LIMIT_PALETTE_WRITE",
    "RATE_LIMIT_PICTURES",
    "RATE_LIMIT_PUBLIC_BLOG_READ",
    "RATE_LIMIT_SLIDE_PICTURE",
    "RATE_LIMIT_SLIDE_REWORD",
    "RATE_LIMIT_SSE_STREAM",
    "RATE_LIMIT_USER_KEY_PREFIX",
    "RATE_LIMIT_USER_STATE",
    "RATE_LIMIT_WORKFLOW_ENDPOINTS",
]
