# AE-0806 — Telegram offers times to post before it says a carousel cannot be approved

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0806-telegram-first-tap
Created: 2026-12-30
Updated: 2026-12-30

## Goal

The owner hears at the first tap why a carousel cannot be approved, and a refused approval leaves the carousel as it was.

## Problem

"Approve" and "Agendar" on the review message offer times to post without asking whether the carousel can be approved. The
refusal comes after a time was chosen.

A second fault of the same path: the claim rules were checked only inside the run the approval starts. A caption or a slide
that broke a rule after the texts were approved made that run fail, so the carousel was marked as failed and the owner was
not told why. The website checks the rules before it takes an approval. The same had been fixed for a missing avatar only.

## Scope

- The first tap of "Approve" and "Agendar" on a review.
- Every approval of the final review by the editorial driver: Telegram, "Publicar agora" and scheduling on the website.
- The messages for a broken claim rule and for a score under the minimum.

## Non-Goals

- Do not refactor unrelated code
- The rules themselves, and the approvals of earlier steps.
- Which message the website shows for a refused publish.

## Acceptance Criteria

- [x] The first tap says why, offers no time and keeps the review with its buttons.
- [x] "Agendar" on the review does the same; a scheduled carousel can still be moved.
- [x] A broken claim rule refuses the approval before its run starts, and the carousel is not marked as failed.
- [x] Asking changes nothing on the carousel.
- [x] A carousel in order, or already approved, is offered the times as before.
- [ ] Seen on the live site.

## Repro Steps

1. Bring a carousel of a company with claim rules to its final review.
2. Write a sentence into the caption that breaks a rule.
3. Tap "Approve" on Telegram, then choose a time.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-30 20:10

Ticket created. Cause read in the code, tests written for both faults, fixed with one check asked at the first tap and again
by the approval.

## Files Touched

- `backend/src/rag_backend/modules/editorial/infrastructure/final_approval_check.py`
- `backend/src/rag_backend/modules/autopilot/infrastructure/editorial_driver.py`, `resume_refusals.py`
- `backend/src/rag_backend/modules/autopilot/application/publish_choice.py`, `owner_approval.py`, `owner_replies.py`
- `backend/tests/features/telegram_first_tap_ae0806.feature`

## Test Evidence

- `tests/unit/modules/autopilot/test_telegram_first_tap_ae0806.py` and `tests/integration/test_telegram_first_tap_ae0806.py`:
  with the fix switched off, 14 of the first 19 tests fail; all pass with it.

## QA Report

Pending.

## Blockers

None.
