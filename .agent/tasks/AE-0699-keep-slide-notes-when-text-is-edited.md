# AE-0699 — Keep a slide's notes and image prompt when its text is edited

Status: Dev Complete
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: developer
Branch: fix/ae-0699-keep-slide-notes
Created: 2026-12-25
Updated: 2026-12-25

## Goal

Saving or repairing slide text changes only the text that was given.

## Problem

A text edit on a finished carousel (`PATCH /api/carousels/{id}/slides`) and the deterministic repair both rebuilt every slide's
`extras` from a record that carries only the visible copy. On all slides, edited or not:

- the longer notes (`long_form_notes`, also the English ones in `translation_en`) were lost;
- the image prompt was replaced by a default text.

Two more effects in the same path:

- An empty English body was read as the Portuguese body. A slide whose English cards say it all then got a false blocker, the false
  report was written over the clean one in the workflow, and the Portuguese text could be stored as the English body.
- Each slide was committed on its own, before the publish marker. A failure in between left new text without the marker.

## Scope

- `carousel_repair_projection.py`: write only the copy that differs from what the row gives; skip unchanged rows.
- `types.py`: one rule for the English body, used by the validated copy and by the English render.
- Edit and repair write the slides through the flush-only write owner, so one commit covers the slides, the marker and the audit.

## Non-Goals

- Restoring slides that already lost their notes (see Follow-ups).
- The content-gate edit path (`_merged_extras`), which already keeps the other extras.

## Acceptance Criteria

- [x] WHEN a text is edited or repaired THE slide SHALL keep every extra the edit does not carry, in both languages.
- [x] WHEN a slide has no changed text THE system SHALL NOT rewrite it, nor report it as updated.
- [x] WHEN an edit leaves out cards THE system SHALL remove them from that language.
- [x] WHEN an English body is empty beside English cards THE system SHALL keep it empty, report no blocker for it, and show no
      Portuguese text on the English slide.
- [x] WHEN an English body is missing without cards, or is Portuguese THE report SHALL still block.
- [x] WHEN a save fails THE slides, the publish marker and the version SHALL stay as they were.

## Gherkin Scenarios

- `backend/tests/features/slide_edit_keeps_notes_ae0699.feature`

## Repro Steps

1. Take a finished carousel whose slides have `long_form_notes`.
2. Save a new heading for one slide.
3. Every slide has lost its notes.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-25

Ticket created and implemented.

## Files Touched

- `carousel_repair_projection.py`, `carousel_slide_edit_service.py`, `carousel_repair_service.py`, `types.py`,
  `editorial_distribution_persist.py` (shared constant only)

## Test Evidence

See `.agent/reports/AE-0699.dev-summary.md`.

## QA Report

Pending.

## Decision Log

- An empty English body counts as intended only when the English side has its own cards. Without cards it is a missing translation and
  is reported as before.
- The English render used the same fallback, so the English slide showed the Portuguese body. It follows the same rule now; hiding
  the blocker alone would have hidden that defect.
- The missing `content_kind` causes no blocker: the shape check reads the cards first. It is dropped only when cards change.

## Follow-ups

- Restore the notes of slides that an edit or repair already damaged, from the workflow checkpoint (`slide_drafts`,
  `translations_en`) where it still exists. Needs a reviewed one-off script.
- The content-gate path keeps English cards that an edit removed only in English (`_symmetric_translation`).

## Blockers

None.
