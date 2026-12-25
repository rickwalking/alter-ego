"""Constants of the saved covers: generated slide-1 covers used again.

``COVER_SOURCE_SAVED`` marks a cover generated for another carousel in the cover
options. ``ERR_SAVED_COVER_NOT_FOUND`` is the one public answer for a cover that is
unknown, hidden, someone else's or another company's.

``LOG_SAVED_COVER_FALLBACK`` says why a carousel refused by a monthly limit kept its
photo instead of taking a saved cover.
"""

from __future__ import annotations

COVER_SOURCE_SAVED = "saved"
ERR_SAVED_COVER_NOT_FOUND = "saved_cover_not_found"
SAVED_COVERS_LIMIT = 1000

LOG_SAVED_COVER_FALLBACK = "saved_cover_fallback"
OUTCOME_SAVED_COVER_GAVE_UP = "gave_up"
REASON_SAVED_COVER_NONE = "no_saved_cover"
REASON_SAVED_COVER_RUN_IN_PROGRESS = "run_in_progress"

__all__ = [
    "COVER_SOURCE_SAVED",
    "ERR_SAVED_COVER_NOT_FOUND",
    "LOG_SAVED_COVER_FALLBACK",
    "OUTCOME_SAVED_COVER_GAVE_UP",
    "REASON_SAVED_COVER_NONE",
    "REASON_SAVED_COVER_RUN_IN_PROGRESS",
    "SAVED_COVERS_LIMIT",
]
