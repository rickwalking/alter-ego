# AE-0804 — A new outline asked for after the final review is not made

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0804-outline-after-send-back
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A person who sends a finished carousel back to its outline and asks for a new one gets a new one.

## Problem

Seen once, on a local copy with the real models (2026-12-29). The request was accepted, and eight seconds later the carousel
waited at the content review with the outline it had. The note was stored but no model was asked. The person is not told.
The code is older than the companies made in the studio, so every studio has it.

Cause: a note is saved in the run before the decision is given to it, and the run reads that write as the end of the step
it waits at. The step was approved in the first round, so the run went on to the next one. The real engine showed the same
at every step, and two more faults of the same write: a note on an approved carousel ended its run, so a send-back with a
note did nothing and none was possible afterwards; and the target of an earlier send-back could win over a new one.

A new outline would also have kept the old texts, since the texts step writes only when there are none or a note asks.

## Scope

- Every step after a send-back, from the final review or from an approved carousel.
- The texts of the slides whose plan changed.

## Non-Goals

- Do not refactor unrelated code
- The texts step, whose revisions work.

## Acceptance Criteria

- [x] A test repeats the steps below and shows the cause.
- [x] The outline is planned again with the note, and its review waits for a person.
- [x] An outline that was sent back and approved as it is goes on without a new plan.
- [x] A note leaves the carousel at its step, at each of the five steps.
- [x] An approved carousel sent back with a note goes to the step asked for.
- [x] Only the texts of the slides whose plan changed are written again.
- [ ] Seen on the live site.

## Repro Steps

1. Bring a carousel to its final review.
2. Send it back to the outline.
3. At the outline review, ask for changes with a note.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-29 15:20

Ticket created.

### 2026-12-29 18:00

Cause found with the real engine and no models. Fixed where the run's state is written, so it holds for every caller.

## Files Touched

- `backend/src/rag_backend/agents/carousel_workflow_engine.py`, `carousel_workflow_graph.py`
- `backend/src/rag_backend/application/services/carousel/outline_rewrite.py`, `phase_artifact_runner.py`
- `backend/tests/features/note_never_decides_ae0804.feature`

## Test Evidence

- `tests/unit/agents/test_note_never_decides_ae0804.py`: 13 of its first 14 tests failed before the fix; all 17 pass.
- 2,156 related unit tests pass.

## QA Report

Pending.

## Blockers

None.
