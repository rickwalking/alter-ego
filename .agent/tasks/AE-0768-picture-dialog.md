# AE-0768 — A large picture dialog with the covers generated earlier

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0768-picture-dialog
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person finds the covers generated for earlier carousels in the editor, and sees enough pictures at once to choose.

## Problem

- "Minhas fotos" holds only the photos a person sent. The covers generated from them were offered by the old cover
  picker and are missing in the editor.
- The dialog is about 500 pixels wide on every screen, with small pictures and the places scrolling away.

## Scope

- "Capas geradas" beside the other places: the newest first, 24 at a time, for the personal studio and every company.
- The rules of the saved covers stay: no hidden ones, none of another company, in the personal studio only the owner's.
- The dialog is up to 1100 pixels wide and 88% of the window high on a desktop, with larger pictures and more columns.
  Title, places and "Fechar" stay; on a phone title and "Fechar" stay.
- Empty pictures while the real ones are read, also for the photos of real people and places.

## Non-Goals

- Hiding a cover from this dialog.
- Cached or stored small pictures.

## Acceptance Criteria

- [x] WHEN a person looks in "Capas geradas" THEN the covers they may use SHALL come, the newest first, a few at a time.
- [x] WHEN one is chosen THEN the carousel SHALL keep a copy, only that slide SHALL change and undo SHALL work.
- [x] WHEN one is chosen THEN it SHALL not count as a new generation.
- [x] WHEN a cover is hidden, of another company or of another person THEN it SHALL be neither listed nor taken.
- [x] WHEN the dialog is open on a desktop THEN title, places and "Fechar" SHALL stay while the pictures scroll.
- [x] WHEN another dialog opens THEN it SHALL keep its size.
- [x] WHEN pictures are being read THEN empty ones SHALL hold their places.
- [x] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/generated_covers_in_editor_ae0768.feature`
- `frontend/tests/features/picture-dialog-ae0768.feature`

## Implementation Plan

- One more source in the list of pictures, read through the shelf of the saved covers.
- A `wide` size for the shared dialog; the default stays.

## Decision Log

- 2026-12-28: a place of its own instead of mixing the covers with "Minhas fotos", since one is sent and the other drawn.
- The newest first, and not the least used as in the old picker: people look for a picture they remember.
- The small pictures grow from 176 to 264 pixels wide, so that they stay sharp in the larger dialog.

## Progress Log

- 2026-12-28: built, and tried in a browser with about a hundred covers on a desktop, a low window, a tablet and a phone.

## Files Touched

- `backend/src/rag_backend/api/routes/carousels/slide_editor_library.py`, `api/schemas/slide_picture.py`
- `backend/src/rag_backend/modules/editorial/infrastructure/saved_covers.py`
- `frontend/src/modules/slide-editor/`, `frontend/src/components/molecules/neon-modal.tsx`

## Test Evidence

See `.agent/reports/AE-0768.dev-summary.md`.
