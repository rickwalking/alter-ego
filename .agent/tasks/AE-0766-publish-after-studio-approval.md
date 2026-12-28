# AE-0766 — Publish a carousel of the autopilot that was approved in the studio

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0766-publish-after-approval
Created: 2026-12-28
Updated: 2026-12-28

## Goal

"Publicar agora" posts an approved carousel on Instagram, also when the autopilot made it.

## Problem

- Approving in the studio does not move the autopilot run. Publishing then skipped the step that moves it, because the
  carousel was approved already, and the run's own check refused the post every time.
- The same happened to a scheduled carousel, to one whose post had failed, and to one whose 72 hours had passed.
- The page only said that the publishing had failed, not why.

## Scope

- The publish of the site takes the run of an approved carousel along, also after a failed post and after the 72 hours.
- The page says why the server refused, in Portuguese and English.

## Non-Goals

- Moving the run at the moment of the approval.
- Scheduling a carousel whose run has expired.

## Acceptance Criteria

- [x] WHEN an approved carousel waits, is scheduled, failed to post or expired THEN "Publicar agora" SHALL post it once.
- [x] WHEN the button is pressed again THEN the post that is out SHALL be answered and nothing SHALL be posted.
- [x] WHEN the run is being worked on or was rejected THEN the post SHALL be refused as before.
- [x] WHEN no run made the carousel THEN it SHALL be posted as before.
- [x] WHEN the server refuses THEN the page SHALL say why in plain words.

## Gherkin Scenarios

- `backend/tests/features/publish_after_studio_approval_ae0766.feature`
- `frontend/tests/features/review-publish-page-ae0749.feature`

## Repro Steps

1. Let the autopilot make a carousel and approve it in the studio.
2. Press "Publicar agora": the answer is 409 `autopilot_run_not_publishing`.

## Decision Log

- 2026-12-28: the run moves when the person publishes, not when they approve. An approval alone must not post anything.
- 2026-12-28: an expired run may go back to publishing, only from the site and only for an approved carousel.

## Progress Log

- 2026-12-28: found on the live site, confirmed in the code and fixed.

## Files Touched

- `backend/src/rag_backend/modules/autopilot/` (approved_publish, owner_steps, state_machine, bootstrap_site_publish)
- `backend/src/rag_backend/api/routes/carousels/publishing.py`
- `frontend/src/modules/publishing/distribution/`, `frontend/src/constants/instagram-publish.ts`

## Test Evidence

See `.agent/reports/AE-0766.dev-summary.md`.
