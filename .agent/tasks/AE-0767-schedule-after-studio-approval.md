# AE-0767 — Schedule an approved carousel whose run ended, and say why Instagram refused

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0767-schedule-after-approval
Created: 2026-12-28
Updated: 2026-12-28

## Goal

"Agendar" works for the same approved carousels as "Publicar agora", and a refusal of Instagram is told in words.

## Problem

- An approved carousel whose run expired or failed to post can be published, but "Agendar" beside it is refused.
- When Instagram refuses a post, the page shows only a code, for example "100".

## Scope

- Scheduling takes an expired or failed run of an approved carousel.
- The page says that the publishing failed and what to do, with the code at the end.

## Non-Goals

- A separate explanation for each code of Instagram.

## Acceptance Criteria

- [x] WHEN an approved carousel whose run expired or failed to post is scheduled THEN its run SHALL take that time.
- [x] WHEN it is not approved or has a post already THEN the schedule SHALL be refused and the run SHALL stay.
- [x] WHEN Instagram refuses a post THEN the page SHALL say so in plain words, with the code at the end.

## Gherkin Scenarios

- `backend/tests/features/site_publish_schedule.feature`
- `frontend/tests/features/review-publish-page-ae0749.feature`

## Repro Steps

1. Approve a carousel of the autopilot in the studio and wait 72 hours.
2. Press "Agendar" and pick a time: the answer is 409 `schedule_not_allowed`.

## Decision Log

- 2026-12-28: found while a second session tested AE-0766; kept apart so that the blocked publish could go out first.

## Progress Log

- 2026-12-28: fixed.

## Files Touched

- `backend/src/rag_backend/modules/autopilot/` (site_schedule, owner_approval, state_machine)
- `frontend/src/modules/publishing/distribution/hooks/use-instagram-publish.ts`, texts in both languages

## Test Evidence

See `.agent/reports/AE-0767.dev-summary.md`.
