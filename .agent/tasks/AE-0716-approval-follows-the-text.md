# AE-0716 — Ask for approval again when an approved text changes, and name the slide that stops the files

Status: Done
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0716-editor-finish
Created: 2026-12-26
Updated: 2026-12-27

## Goal

An approval counts for the text it was given to, and the editor always says which slide stops the files.

## Problem

Three findings of the browser testers, and one that came with them:

- A company's approved carousel stayed approved after its text was changed. The new text was never scored.
- A word too long for the slide could be approved. Finishing then failed with a server error that named nothing.
- A carousel whose files could not be made stopped the worker from making the files of the ones behind it.
- A final approval held by the scores was also logged as a failed run.

## Scope

- Finishing in the editor, and the text changes on the publish page.
- The size check when a slide is approved in the editor.
- The worker step that makes waiting files.
- The check that reports runs that did not move on.

## Non-Goals

- Scoring in the same request as the change: it takes longer than the site's proxy waits.
- Personal carousels and carousels without a quality rubric.

## Acceptance Criteria

- [x] WHEN the Portuguese text of a company's approved carousel changes THE system SHALL take the approval back and clear the old scores.
- [x] WHEN that carousel is approved again THE system SHALL score the new text first.
- [x] WHEN only a size or the English text changes THE approval SHALL stay.
- [x] IF the carousel is public or its review cannot open again THEN the change SHALL be refused and nothing stored.
- [x] WHEN a changed slide is approved in the editor THE system SHALL refuse a text that does not fit.
- [x] IF making the files fails because of a text THEN the answer SHALL name the slide.
- [x] WHEN finishing takes the approval back THE editor SHALL say so and lead to the review.
- [x] IF the files of one carousel cannot be made THEN the worker SHALL go on with the others and try that one again after 30 minutes or when it changes.
- [x] WHEN the scores hold an approval THE run SHALL not be reported as failed.

## Gherkin Scenarios

- `backend/tests/features/edit_after_approval_ae0716.feature`
- `backend/tests/features/republish_goes_on_ae0716.feature`
- `frontend/tests/features/edit-after-approval-ae0716.feature`

## QA Checklist

- [x] Gates of the touched sides
- [x] In the testers' browser: approval, editor and English-only change

## Progress Log

- 2026-12-26: a change opens the final review again, the way a cover change already does.

## Final Summary

Merged in #445 on 2026-12-26 (UTC) and live on production.
