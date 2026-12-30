# AE-0804 — A new outline asked for after the final review is not made

Status: Intake
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: TBD
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A person who sends a finished carousel back to its outline and asks for a new one gets a new one.

## Problem

Seen once, on a local copy with the real models (2026-12-29). The request was accepted, and eight seconds later the carousel
waited at the content review with the outline it had. The note was stored but no model was asked. The person is not told.
The cause is not known yet. The code is older than the companies made in the studio, so every studio may have it.

## Scope

- The outline step after a send-back from the final review.

## Non-Goals

- Do not refactor unrelated code
- The texts step, whose revisions work.

## Acceptance Criteria

- [ ] A test repeats the steps below and shows the cause.
- [ ] The outline is planned again with the note, and its review waits for a person.
- [ ] An outline that was sent back and approved as it is goes on without a new plan.

## Repro Steps

1. Bring a carousel to its final review.
2. Send it back to the outline.
3. At the outline review, ask for changes with a note.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [ ] Tests

## Dependencies

None.

## Progress Log

### 2026-12-29 15:20

Ticket created.

## Files Touched

Pending.

## Test Evidence

Pending.

## QA Report

Pending.

## Blockers

None.
