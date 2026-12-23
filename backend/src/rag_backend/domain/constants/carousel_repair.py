"""Constants for the deterministic carousel repair endpoint.

The repair endpoint runs the bounded deterministic repair pipeline over a
carousel's localized slides and writes the fixed copy to both the
``carousel_slides`` projection and the LangGraph checkpoint (the two-commit
contract). These constants name the log/audit events and the workflow-state
keys the repair path reads and writes.

``COMPANY_FIX_*`` bound the model fix that follows it on a company's carousel.
``COMPANY_FIX_SECONDS`` stays under the 300 s the proxy waits for an answer.
"""

from __future__ import annotations

LOG_EVENT_REPAIR_APPLIED = "carousel_deterministic_repair_applied"
LOG_EVENT_REPAIR_NOOP = "carousel_deterministic_repair_noop"
LOG_COMPANY_REVIEW_NOT_REOPENED = "carousel_company_review_not_reopened"
LOG_EVENT_DRIFT_DETECTED = "carousel_repair_drift_detected"
LOG_EVENT_DRIFT_CONVERGED = "carousel_repair_drift_converged"

AUDIT_EVENT_REPAIR_APPLIED = "carousel.repair.applied"
AUDIT_AGGREGATE_CAROUSEL = "carousel"

REPAIR_STATUS_REPAIRED = "repaired"
REPAIR_STATUS_NOOP = "noop"

COMPANY_FIX_ATTEMPTS = 2
COMPANY_FIX_SECONDS = 240.0
COMPANY_FIX_TRACE_PHASE = "autofix"
COMPANY_FIX_AGENT_NAME = "slide_fixer"

REPAIR_STORE_PROJECTION = "projection"
REPAIR_STORE_CHECKPOINT = "checkpoint"

__all__ = [
    "AUDIT_AGGREGATE_CAROUSEL",
    "AUDIT_EVENT_REPAIR_APPLIED",
    "COMPANY_FIX_AGENT_NAME",
    "COMPANY_FIX_ATTEMPTS",
    "COMPANY_FIX_SECONDS",
    "COMPANY_FIX_TRACE_PHASE",
    "LOG_COMPANY_REVIEW_NOT_REOPENED",
    "LOG_EVENT_DRIFT_CONVERGED",
    "LOG_EVENT_DRIFT_DETECTED",
    "LOG_EVENT_REPAIR_APPLIED",
    "LOG_EVENT_REPAIR_NOOP",
    "REPAIR_STATUS_NOOP",
    "REPAIR_STATUS_REPAIRED",
    "REPAIR_STORE_CHECKPOINT",
    "REPAIR_STORE_PROJECTION",
]
