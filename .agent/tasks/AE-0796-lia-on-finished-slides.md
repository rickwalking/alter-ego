# AE-0796 — The writer answers on the slides of a finished carousel

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0796-lia-on-finished-slides
Created: 2026-12-29
Updated: 2026-12-29

## Goal

"Peça para a Lia mudar" works on every slide the editor lets a person change, also after the carousel is finished.

## Problem

Seen on the live site: four requests in a row were refused and the page only said that it did not work.

- The slides of a finished carousel all count as approved. The page lets a person edit them, but the API refused to
  reword an approved slide (`slide_locked`).
- The editor opened with the slides the page had read during the pictures step. The carousel had been finished since, so
  the first requests named an older draft and were refused with a conflict.

## Scope

- A suggestion can be asked for a slide of a finished carousel. Accepting it is an ordinary edit, which opens the slide.
- The editor opens with the slides there are now.

## Non-Goals

- An approved slide before the final review stays locked for the writer.

## Acceptance Criteria

- [x] WHEN a suggestion is asked on a finished carousel THEN it SHALL come back like on any other slide.
- [x] WHEN it is accepted THEN the slide SHALL no longer count as approved.
- [x] WHEN the carousel moved on since the page read it THEN the editor SHALL open with what there is now.
- [x] WHEN a slide is approved before the final review THEN asking SHALL still be refused.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/slide_reword_ae0709.feature`: "A finished carousel asks its writer too"
- `frontend/tests/features/slide-reword-ae0709.feature`: "The carousel moved on since the page last read it"

## Repro Steps

1. Follow a carousel through its pictures until the final review.
2. Open the editor, choose the title and ask the writer for a change.

## Affected Areas

- [x] Backend
- [x] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

- 2026-12-29: cause found in the server log and reproduced; fixed with a test for each cause.

## Files Touched

- `backend/src/rag_backend/modules/slide_editor/application/reword.py`
- `frontend/src/modules/slide-editor/components/slide-editor-page.tsx`

## Test Evidence

See `.agent/reports/AE-0796.dev-summary.md`.

## Blockers

None.
