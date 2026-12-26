# AE-0724 — A final review that comes to an end

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: feat/ae-0724-final-approval
Created: 2026-12-26
Updated: 2026-12-26

## Goal

Correcting what the final review asked for is enough to finish a company's carousel.

## Problem

The final review of a company's carousel reads the whole text again after each correction and knows nothing of its last review. It finds something else every time, also on slides nobody touched, so the approval never comes. A person who disagrees has no way to go on.

## Scope

- The final review of carousels of a company, from the second scoring of the finished text on.

## Non-Goals

- The scores of the drafts, personal carousels and carousels without a quality rubric.
- The claim rules of the law: they are another check, before the scores, and take no reason.
- A carousel that could not be scored: approving again repeats the scoring, as before.

## Acceptance Criteria

- [x] WHEN a corrected text is scored again THE reviewer SHALL get its last scores and comments and the slides that changed.
- [x] IF a review adds a point on a slide that did not change THEN THE system SHALL leave it out of the scores.
- [x] WHEN two reviews in a row fail THE final review SHALL let a person approve the scored text with a written reason.
- [x] THE reason, the person, the time and the low scores SHALL be stored with the scores and in the audit log.
- [x] IF a claim rule is broken THEN the approval SHALL be refused, with or without a reason.
- [x] IF the text changed after it was scored THEN the new scores SHALL decide, with or without a reason.
- [x] THE autopilot and a publish SHALL not be able to give a reason.

## Gherkin Scenarios

- `backend/tests/features/final_review_rounds_ae0724.feature`
- `frontend/tests/features/final-review-with-reason-ae0724.feature`

## QA Checklist

- [x] Gates of the touched sides
- [ ] On a local copy, then on production, with a carousel of the test company

## Notes

- A carousel already waiting has no counted reviews: it needs two more failed ones before the reason is offered.
- No database change: the last review is kept in the workflow state.
- A real mistake on an unchanged slide that the first review missed is not raised later. The claim rules still read every slide each time.

## Progress Log

- 2026-12-26: found by the testers; a carousel of the test company got new objections in every round.
- 2026-12-26: built; suites and gates pass locally, mutation is read from the pull request.
