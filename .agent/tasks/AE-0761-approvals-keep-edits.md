# AE-0761 — An approval never leaves out changes made in the editor

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0761-approvals-keep-edits
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Changes a person saved in the slide editor are never left out of the files without a word.

## Problem

- The daily autopilot approves the pictures step without looking for saved changes in the editor. The files are then made with the old texts, and the changes only stay in the versions.
- An approval on Telegram at the final review publishes the files as they are, also when the editor holds newer changes.
- The buttons of the dashboard show a notice, and the dashboard's own autopilot waits. The two above do neither.
- The API takes 5 or 6 points for a list, and the company template draws 4. The others are missing from the files without a warning. The page stops at 4.

## Scope

- The daily autopilot stops at the pictures step while saved changes are not applied, and the owner is told once. It goes on by itself when the carousel is back at its final review.
- An approval on Telegram at the final review is refused while the editor holds changes the files do not have, with a message that says so and where to go.
- A changed list with more points than the template draws holds the slide. A stored list that already has more stays as it is.

## Non-Goals

- Applying the changes by itself.
- A carousel that was approved before the change: its scheduled publication goes on.
- Steps before the pictures: a change made there is kept and goes along with the approval of the pictures.

## Acceptance Criteria

- [x] WHEN the daily autopilot reaches the pictures step and the editor holds saved changes THEN it SHALL approve nothing, stop and tell the owner once.
- [x] WHEN the pictures are approved in the editor or on the dashboard after that THEN the run SHALL go on at the final review.
- [x] WHEN a person approves on Telegram and the editor holds changes the files do not have THEN nothing SHALL be approved or published, and the answer SHALL say why.
- [x] WHEN a person changes a list to more points than the slide draws THEN the slide SHALL be held.
- [x] WHEN nobody edited THEN every approval SHALL work as before.

## Gherkin Scenarios

- `backend/tests/features/approvals_keep_edits_ae0761.feature`

## Implementation Plan

- One check in `InProcessEditorialDriver.resume`, which every Telegram and autopilot approval uses, with a new `ResumeStatus` answered like `RENDER_PENDING`.
- Reuse `has_unapplied_edit` of the dashboard autopilot, extended to finished files, from a place both may import.

## Progress Log

- 2026-12-28: found in the independent test of AE-0759; the paths were read in the code.
- 2026-12-28: full local run green; an independent test of the commit passed.
