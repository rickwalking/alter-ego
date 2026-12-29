# AE-0783 — The final review says what is wrong

Status: Dev Complete
Tier: T2
Priority: High
Type: Bug
Area: Cross-cutting
Owner: Unassigned
Agent Lane: developer → qa → release
Branch: fix/ae-0783-review-says-what-is-wrong
Kanban Card: TBD
Created: 2026-12-28
Updated: 2026-12-28

## Goal

At the final review the agent names the real faults of the carousel, each with its slide
and the way to it. It says that there is nothing to look at only when every check ran and
found nothing, and it says which check could not run.

## Problem

Test carousels with empty pictures, English titles in the Portuguese texts, cut points and
another person on the last slide were answered with "Nothing to look at".

The page only repeated the report the content step had stored, and the rubric scores:

- The report knows nothing of pictures, sources or the person on the last slide.
- Its language rule needs two marker words, so a short English title passes. Its rule for
  cut texts leaves out the first and the last slide.
- Personal carousels are never scored.
- A carousel without a report, or with a step running, was also told as "nothing".

## Scope

- Checks on the finished carousel, run when its state is read at the final review: texts,
  pictures, sources, last slide, and whether a company's scores are there.
- The page lists the points, says what could not be checked and lets a person check again.

## Non-Goals

- The person on the last slide itself (AE-0776).
- Holding the approval: every new point is a warning.
- Judging whether a personal text is true: no model reads personal carousels here.
- Storing the address of the research sources.

## Acceptance Criteria

- [x] A slide without a picture, or with one plain colour, is named.
- [x] Texts in the other language, in one language only, or cut are named with their slide.
- [x] Sources without an address and another person on the last slide are named.
- [x] "Nothing to look at" shows only after every check ran without a point.
- [x] A check that could not run is named, and can be asked for again.
- [x] Every text exists in Portuguese and in English.

## Gherkin Scenarios

- `backend/tests/features/final_review_checks_ae0783.feature`
- `frontend/tests/features/final-review-findings-ae0783.feature`

## Delta

### ADDED

- `final_review` in the workflow state: `points` and `not_checked`. Present only while the
  carousel waits at the final review.

### MODIFIED

- What the review page lists and how it sums it up.

### REMOVED

- None.

## Affected Areas

- Backend: final review checks, workflow state route
- Frontend: review page
- Database: none
- API: one optional field in the workflow state
- Tests: unit, integration, page
- Docs: `docs/architecture/openapi.json`
- Prompts/LLM: none
- Observability: a warning in the log for each check that breaks
- Deployment: none

## Dependencies

- Blocks:
- Blocked by:
- Related: AE-0776, AE-0781

## Implementation Plan

1. Checks as pure functions over the stored slides and files.
2. The state route adds them at the final review.
3. The page merges the points and tells the state of the check.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-28

Cause confirmed on stored test carousels, checks and page changed. After a look in the
browser: one line for the same fault on several slides, and plain names for the texts.

## Files Touched

See the pull request.

## Test Evidence

See `.agent/reports/AE-0783.dev-summary.md`.

## QA Report

Pending.

## Decision Log

- The checks run on read and are not stored, so they never go out of date.
- The research does not keep addresses today, so a researched carousel gets the point about
  its sources until it does.

## Blockers

None.

## Final Summary

Pending.
