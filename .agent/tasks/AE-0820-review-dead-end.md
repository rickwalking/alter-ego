# AE-0820 — A carousel sent back by its final review cannot be finished again

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0820-review-dead-end
Created: 2026-12-30
Updated: 2026-12-30

## Goal

A person who asks for other texts at the final review approves the new slides and gets back to the review, with new files.

## Problem

Found on a local copy, on 2 of 2 carousels: after "Ask for changes" at the final review the texts are written again and
the workflow waits at the pictures. The slides step then shows every slide as approved and a disabled "Save changes". It
never becomes "Finish and continue", so the carousel cannot be reviewed, published or downloaded any more.

A carousel keeps the status `completed` when it is sent back, because its earlier files stay. The editor read that status
before it looked at the step of the workflow, and opened the carousel as finished. Saving then only edited the slides and
made the files again; it decided nothing.

## Scope

- Which slides and which stage the editor opens.
- The approvals a finish without an edit leaves behind.

## Non-Goals

- A carousel sent back to its research or outline. The editor still shows its earlier slides until new texts are written.
- A data repair. Carousels that are already stuck open correctly after the deploy.

## Acceptance Criteria

- [x] WHEN a carousel with files is sent back to its texts or pictures THEN the editor SHALL open the slides of the workflow, none of them approved.
- [x] WHEN every slide is approved and finished THEN the files SHALL be made from the new texts and the final review SHALL open.
- [x] WHEN only the pictures are asked for again THEN the approvals of the earlier ones SHALL not count.
- [x] WHEN a stuck carousel was saved as if it were finished THEN it SHALL go on, with that change.
- [x] WHEN a carousel stands at its last step THEN it SHALL be edited, saved and made into files as before.
- [x] WHEN a changed slide waits in the editor THEN an approval from outside it SHALL be held; edits of the texts from before the send-back SHALL hold nothing.
- [ ] Seen on the two stuck carousels.

## Gherkin

`backend/tests/features/review_sends_back_ae0820.feature`

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None. AE-0806 asks the same check for waiting edits; its call is unchanged.

## Progress Log

### 2026-12-30

Repeated with the real workflow graph and fixed on the branch.

## Files Touched

See `.agent/reports/AE-0820.dev-summary.md`.

## Test Evidence

See `.agent/reports/AE-0820.dev-summary.md`.

## QA Report

Pending.

## Blockers

None.
