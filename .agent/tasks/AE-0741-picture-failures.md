# AE-0741 — A failed picture is told, and each carousel uses its own pictures

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0741-picture-failures
Created: 2026-12-27
Updated: 2026-12-27

## Goal

When a picture cannot be made, the page says which one and offers a new try. A carousel never shows a picture from the folder of another carousel.

## Problem

- One picture was refused. The step ended as failed in the carousel's row, but the page read the stored workflow state, which still said "approved". It showed "Aprovar Fase" and named no slide.
- Pictures are found again by what was asked for. Two carousels that asked for the same picture got the same file, also across companies. The export of the second one then failed, because the file was not in its folder.

## Scope

- The state answer carries the failure of the last run, unless a review waits for a person.
- The page does not let the first events of the stream hide a failure.
- The failure notice holds the new try. With named slides it does not say to start over.
- A picture is used again only when it is in the carousel's own folder.

## Non-Goals

- Moving the pictures of carousels made before. One finished carousel has six slides that point to another one of the same owner; its files are ready and stay as they are.

## Acceptance Criteria

- [x] WHEN a run breaks and no review waits for a person THEN the state SHALL say failed.
- [x] WHEN a review waits for a person THEN a failure SHALL not close it.
- [x] WHEN the stream says that a failed step is approved THEN the page SHALL read the state before it changes.
- [x] WHEN pictures failed THEN the notice SHALL name the slides, offer the new try first and not say to start from the beginning.
- [x] WHEN a step breaks while the page is open THEN the page SHALL ask every two seconds what can be done, and SHALL not offer to start over before it knows.
- [x] WHEN a step breaks for the first time THEN nothing SHALL say that a new try failed, and no internal code SHALL show.
- [x] WHEN two carousels ask for the same picture THEN each SHALL have its own file.
- [x] WHEN pictures are made again THEN the ones the carousel has SHALL be kept.
- [x] Seen again on a real local run with a refused picture, with the new notice.

## Gherkin Scenarios

- `backend/tests/features/picture_failures_ae0741.feature`
- `frontend/tests/features/picture-failures-ae0741.feature`

## Progress Log

- 2026-12-27: both fixes written with their tests. A read-only count on the live site found one carousel with pictures of another, both of the same owner.
- 2026-12-27: a real run with a refused picture passed on state, names, retry and own files. It found that starting over was the only button for about ten seconds; the page now asks at once.
- 2026-12-27: the run was repeated with the new notice: named slide, new try first, a second refusal told as such, then one picture asked for and five kept. Left for later: for a moment, while a new try is taken up, older lines about the run still show beside the queue line.
