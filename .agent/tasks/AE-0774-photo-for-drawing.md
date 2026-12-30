# AE-0774 — A photo in the place of the drawing on a company's slides

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0774-framed-photo
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A company can show a real photo on its slides, with a look that belongs to its template.

## Problem

The template of the companies draws an object on most slides and has no place for a picture. The editor therefore offers
no picture there, while the personal studio has photos, uploads and a search.

## Scope

- On a slide with a drawn object, a chosen photo takes its place as a slightly turned paper print, as large as the text
  leaves it.
- The credit of a photo of others is on the lower edge of the print.
- The same dialog as for other slides: a sent photo, pictures of this and other carousels of the company, photos of real
  people and places. Zoom, position, light and filters work.
- "Voltar ao desenho" brings the drawing back.

## Non-Goals

- Pictures generated for a company's slides.
- A photo on lists, checklists or the last slide.

## Acceptance Criteria

- [x] WHEN a photo is chosen THEN only that slide SHALL show it, in the place of the drawing and its labels.
- [x] WHEN no photo is chosen THEN the slides SHALL be drawn exactly as before.
- [x] WHEN the photo is one of others THEN its author and licence SHALL be on the print, in full.
- [x] WHEN a photo is filtered or moved THEN the files SHALL still be made, and the template's own checks SHALL stay.
- [x] WHEN a slide has no drawing THEN no photo SHALL be offered.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/photo_for_drawing_ae0774.feature`
- `frontend/tests/features/photo-for-drawing-ae0774.feature`

## Implementation Plan

- The look of a slide already names a chosen picture; the paper template draws it.
- The rules of a placed and filtered picture move to a module both templates use.

## Decision Log

- 2026-12-28: a paper print instead of a picture behind the text, to keep the look of cut paper and readable texts.
- The visual checks skip what lies inside the photo only: a filter there is a person's choice.

## Progress Log

- 2026-12-28: built, checked in full and tried in a browser.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/`
- `backend/src/rag_backend/modules/slide_editor/application/pictures.py`
- `frontend/src/modules/slide-editor/`

## Test Evidence

See `.agent/reports/AE-0774.dev-summary.md`.
