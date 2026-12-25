"""Constants of the saved covers: generated slide-1 covers used again.

``COVER_SOURCE_SAVED`` marks a cover generated for another carousel in the cover
options. ``ERR_SAVED_COVER_NOT_FOUND`` is the one public answer for a cover that is
unknown, hidden, someone else's or another company's.
"""

from __future__ import annotations

COVER_SOURCE_SAVED = "saved"
ERR_SAVED_COVER_NOT_FOUND = "saved_cover_not_found"
SAVED_COVERS_LIMIT = 1000

__all__ = [
    "COVER_SOURCE_SAVED",
    "ERR_SAVED_COVER_NOT_FOUND",
    "SAVED_COVERS_LIMIT",
]
