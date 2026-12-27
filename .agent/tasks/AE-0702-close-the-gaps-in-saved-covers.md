# AE-0702 — Close the gaps in saved covers

Status: Done
Tier: T1
Priority: Medium
Type: Bug
Area: Cross-cutting
Owner: developer
Branch: fix/ae-0702-saved-cover-follow-ups
Created: 2026-12-25
Updated: 2026-12-27

## Goal

Saved covers (AE-0688) say what happens when something goes wrong, stay with their company and work with the keyboard.

## Problem

Found by the independent QA of AE-0688 and checked in the code:

1. At a monthly limit the autopilot tried three times without a pause, so a lock held for a moment used them all up. It gave up without a log line.
2. The publish step showed nothing while the saved covers were loading or when they failed to load.
3. A cover whose carousel was deleted during the generation was stored without a company, which means "personal". Companies cannot
   generate covers yet, so no such cover exists.
4. An administrator on someone else's personal carousel saw the heading "Saved covers" above nothing.
5. On Telegram the numbered buttons were sent even when their pictures were not.
6. After "Hide" the focus was lost, and the arrow keys did nothing among the covers.
7. No test covered a real limit refusal up to the saved cover, nor a cover change on Telegram up to the refusal of the old review.

## Scope

- The seven points above.

## Non-Goals

- Asking for a saved cover again at later gates (see Decision Log).
- A new column on `carousel_cover_generations`.
- Arrow keys in the other radio groups of the studio.

## Acceptance Criteria

- [x] WHEN another change holds the carousel for a moment THE autopilot SHALL try again after a short pause, two seconds in all at most.
- [x] WHEN the autopilot keeps the photo THE log SHALL name the reason once.
- [x] WHEN the saved covers are loading or fail to load THE publish step SHALL say so.
- [x] WHEN a carousel is deleted during its generation THE cover SHALL belong to the company of that carousel; with no known company
      nothing SHALL be stored.
- [x] WHEN none of a carousel's saved covers is in the reader's library THE publish step SHALL show no block.
- [x] WHEN Telegram does not take the pictures THE owner SHALL get a message and no numbered button.
- [x] WHEN a cover is hidden THE focus SHALL go to "Undo", and after "Undo" to the cover that came back.
- [x] WHEN an arrow key is pressed on a cover THE focus SHALL move and nothing SHALL be chosen.

## Gherkin Scenarios

- `backend/tests/features/saved_covers_follow_ups_ae0702.feature`
- `frontend/tests/features/saved-covers-follow-ups-ae0702.feature`

## Repro Steps

See Problem; each scenario starts from one of the points.

## Affected Areas

- [x] Backend
- [x] Frontend
- [x] Tests

## Dependencies

- Related: AE-0688, ADR-0035

## Progress Log

### 2026-12-25

Ticket created and implemented.

## Files Touched

- Autopilot: `saved_cover_fallback.py`, `saved_cover_actions.py`, `owner_ports.py`, `telegram_reply.py`
- Generation: `cover_generation.py`, `cover_generation_runner.py`, `carousel_cover_generation.py`
- Studio: `saved-cover-options.tsx`, `saved-cover-choice.tsx`, `saved-cover-library.tsx`, `saved-cover-load-state.tsx`, `cover-block.tsx`,
  `use-saved-cover-focus.ts`, `use-saved-cover-hiding.ts`
- Docs: ADR-0035

## Test Evidence

See `.agent/reports/AE-0702.dev-summary.md`.

## QA Report

Pending.

## Decision Log

- No text was added. The publish step uses the create form's loading and error texts; Telegram uses "A capa não pode mudar agora".
- The company travels with the generation run in memory. That is enough: a restart loses the run itself and its generation is later
  marked failed, so no image can arrive without the company it started with. A column is not needed.
- Later gates do not ask for a saved cover. A refused start leaves no generation row, so a gate could not tell a carousel that missed
  its saved cover from one whose owner went back to the photo. That needs a stored mark.
- The arrow keys only move the focus, unlike in the board's view switch: on the publish step a choice renders slide 1 again at once.
- The pause suits the line per company (AE-0700). It is spent inside the job that already runs, at most two seconds, with no lock or
  database session held. The order of the waiting jobs, their retry times and the turns of the companies do not depend on it.
  With two carousels at once (AE-0701) it holds up nobody else, and two automatic carousels never run together.

## Blockers

None.

## Final Summary

Merged in #431 on 2026-12-26 (UTC) and live on production.
