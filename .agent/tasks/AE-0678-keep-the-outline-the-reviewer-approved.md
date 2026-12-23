# AE-0678 — Keep the outline the reviewer approved

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Backend
Owner: Unassigned
Agent Lane: developer → qa → release
Branch: fix/ae-0678-keep-the-approved-outline
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The outline and the slide-1 opening a reviewer approves are the ones the carousel is written from.

## Problem

LangGraph replays an interrupted step from its beginning on every resume. The outline step plans the
deck before it pauses, and nothing saved that plan, so approving it planned the deck again:

- the openings were written again, and slide 1 got one the reviewer never saw;
- a POV outline has no response cache, so the whole plan was replaced;
- one to two and a half extra minutes of the reasoning model per carousel (measured).

The content step had the same defect and was fixed in AE-0405. Requesting changes only worked because
of the accidental replay: the first request planned again, a second one did nothing.

## Scope

- The outline step of the carousel workflow, for every content mode and business profile.

## Acceptance Criteria

- [x] Approving commits the outline shown at the review, with no further call to the planning model.
- [x] Requesting changes at the first outline review plans a new outline, every time.
- [x] An opening picked during the review still reaches slide 1.
- [x] A plan that fails after a change request can be retried, and an approval sent meanwhile does not pass the review.

## Non-Goals

- Giving the reviewer's note to the planning model. The outline prompt receives an empty revision note
  today; that is a separate change because it alters what the personal prompts receive.
- A workflow already waiting at the outline review when this ships: its first approval behaves as before,
  and a change request plans twice.
- Sending a finished carousel back from the final review to the outline. A change request there still
  skips the outline review and keeps the slides of the old outline, as before; it needs its own ticket.
- A run stopped by the reaper between the pause and the save: approving plans again, as before.

## Gherkin Scenarios

`backend/tests/features/approved_outline_kept_ae0678.feature`

## Progress Log

- 2026-12-22: reproduced with a real workflow on an in-memory checkpointer, then fixed.
