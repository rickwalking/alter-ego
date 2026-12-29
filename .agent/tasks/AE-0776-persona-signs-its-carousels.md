# AE-0776 — A persona signs its own carousels

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0776-persona-signs
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A carousel written with a persona is signed by that persona on the last slide and at the end of its texts, never by the
owner of the studio.

## Problem

The last slide, the caption, the LinkedIn post and the article always showed the studio's name, handle, photo and site,
whichever persona was chosen.

## Scope

- A persona keeps a public name, a handle, a photo, a site and a closing sentence for each language and goal.
- A new carousel keeps the identity its persona had when it was created.
- The last slide's name, handle, site and photo can be changed in the editor for one carousel.
- A part the persona lacks is left out, and the editor says so.

## Non-Goals

- Changing carousels that already exist.
- New designs for the last slide.

## Acceptance Criteria

- [x] WHEN two personas of one studio write carousels THEN each SHALL be signed by its own, in Portuguese and English.
- [x] WHEN a persona lacks a part THEN it SHALL be left out and flagged, never taken from the owner.
- [x] WHEN the persona is the studio's own THEN its carousels SHALL stay as they were.
- [x] WHEN a person changes the signature in the editor THEN preview and files SHALL agree.
- [x] WHEN a persona changes THEN carousels that exist SHALL keep their signature.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/persona_signs_ae0776.feature`
- `frontend/tests/features/persona-signs-ae0776.feature`

## Implementation Plan

- One stored identity on the persona and one on the carousel, empty for what exists today.
- The renderer and the texts read the identity from one place.

## Decision Log

- 2026-12-28: the carousel keeps its own copy, so a later change of the persona does not alter finished work.
- 2026-12-28: both columns are added by the existing one-time step of the deploy.

## Progress Log

- 2026-12-28: built and tried in the browser with a personal and a company carousel.
- 2026-12-28: full run; four older tests of the slide look got the new empty field.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/identity.py`
- `backend/src/rag_backend/infrastructure/database/carousel_author.py`
- `backend/src/rag_backend/modules/slide_editor/application/closing.py`
- `frontend/src/app/dashboard/personas/`
- `frontend/src/modules/slide-editor/`

## Test Evidence

See `.agent/reports/AE-0776.dev-summary.md`.
