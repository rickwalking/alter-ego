# AE-0755 — Go on editing after the approval, and only save again

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0755-edit-after-approval
Created: 2026-12-27
Updated: 2026-12-27

## Goal

An approved carousel can be changed at any time, and saving is all it takes.

## Problem

- An approved slide is locked until "Reabrir slide" is pressed, then changed, approved again, and only then the whole carousel is finished.
- Nothing says that a carousel already on Instagram does not change there.

## Scope

- No lock: a change on an approved slide makes it a draft again.
- A finished carousel has one button, "Salvar mudanças". It approves what was changed, runs the same checks and makes the files again. A slide a check holds is shown with the reason.
- Before the final approval "Aprovar slide" stays; "Reabrir slide" is gone.
- A notice on a carousel that is already on Instagram.

## Non-Goals

- Changing a post on Instagram; it cannot be changed there.
- The rules for the scored texts of a company: a changed text still needs a new approval, and a public carousel keeps its Portuguese texts.

## Acceptance Criteria

- [x] WHEN a person changes a slide of a finished carousel and saves THEN the files SHALL be made again without another step.
- [x] WHEN a check holds the change THEN the slide SHALL be shown with the reason and no files SHALL be made.
- [x] WHEN the change is undone THEN there SHALL be nothing to save.
- [x] WHEN an approved slide is changed before the final approval THEN it SHALL wait for its approval again.
- [x] WHEN the carousel is on Instagram THEN the editor SHALL say that the post does not change.
- [x] WHEN a public company carousel is opened THEN its Portuguese texts SHALL be closed, and a change left from before SHALL be named and can be put back.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/edit_approved_slides_ae0755.feature`
- `frontend/tests/features/edit-approved-slides-ae0755.feature`
