# AE-0775 — A carousel whose slides hold the pictures says what to fix

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0775-held-slides
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Nobody is stuck in the Slides step: the page says what holds the pictures and leads there, and points a list needs are
written by the text repair.

## Problem

- The editor offered "Criar as imagens assim" even when its own checks, or a low voice score nobody worked on, made the
  API refuse it.
- A summary or closing slide with too few points was only repaired when the outline had three points to split. Otherwise
  the carousel was held and nothing told a person how to add points.
- "Aprovar slide" was disabled with a reason only in a tooltip.

## Scope

- The text repair opens empty points, asks the model for them from what the carousel says, and takes out those nobody
  wrote.
- The notice lists each held slide with its reason and a link; the button appears only when nothing known refuses it.
- The check on the slide offers "Adicionar ponto" or leads to the text that is still empty.
- The approval says beside its button what it waits for.

## Non-Goals

- Loosening the minimum voice score or any check.

## Acceptance Criteria

- [x] WHEN a summary or closing slide has too few points THEN the repair SHALL ask for the missing ones only.
- [x] WHEN the model does not answer THEN the slide SHALL be as it was.
- [x] WHEN a check holds a slide THEN the notice SHALL name it, link to it, and offer no button.
- [x] WHEN the voice score holds the texts and nothing changed THEN no button SHALL be offered.
- [x] WHEN the pictures are held THEN a disabled approval SHALL name the slides to correct.
- [x] WHEN a summary or closing slide has points THEN the slide SHALL draw them, also beside a main text.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/missing_points_ae0775.feature`
- `frontend/tests/features/held-slides-ae0775.feature`

## Implementation Plan

- A small module opens and closes the points; the repair loop and its released prompt stay as they are.
- The page works out what would refuse the pictures from the state it already has.

## Decision Log

- 2026-12-28: the minimum voice score stays; whether to change it is the owner's decision.
- 2026-12-28: carousels already held are not repaired by themselves; a person adds the points or asks for another version.
- 2026-12-28: a layout of heading and text no longer hides the points a summary or closing slide must have. Finished
  owner carousels are not affected: none of them uses such a layout.

## Progress Log

- 2026-12-28: built; full checks green; pull request opened.
- 2026-12-28: review found points that were asked for and never drawn; fixed, checks run again.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/`
- `frontend/src/modules/slide-editor/`

## Test Evidence

See `.agent/reports/AE-0775.dev-summary.md`.
