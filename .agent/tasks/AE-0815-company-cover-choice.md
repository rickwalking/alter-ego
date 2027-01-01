# AE-0815 — The cover of a company's carousel: the design's, a person, or a free photo

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full Stack
Owner: Unassigned
Branch: feat/ae-0815-company-cover-choice
Created: 2027-01-01
Updated: 2027-01-01

## Goal

In every company studio, the create form lets a person choose what the first slide shows: what the design makes, a photo of a person they send, or a photo of the free libraries with its author.

## Problem

A company can put a photo on a slide only in the editor, after the carousel was written, and with generated pictures a cover is made that nobody asked for.

## Scope

- The choice at creation, kept in the profile that is stored with the carousel. Nothing is stored without it.
- A photo is sent or taken before the carousel exists. The company keeps it for a day, in a folder of its own; the carousel gets a copy.
- The person says first that they answer for the use of the photo, for both sources.
- The photo becomes the look of slide 1 when the texts are first written, so the editor, the files, the credit and the final review treat it like a photo chosen in the editor.
- No picture is generated for a first slide that shows a photo.

## Non-Goals

- Rubrics, a knowledge base, social accounts.
- A generated picture of a named person.
- Any change for the personal studio or for carousels the autopilot creates.

## Acceptance Criteria

- [x] WHEN a person of a company creates a carousel without the choice THEN what is stored SHALL be what it was before.
- [x] WHEN a photo was chosen THEN slide 1 SHALL show it in every design, with the author and the licence of a free photo.
- [x] WHEN a photo was chosen THEN no picture SHALL be generated for slide 1.
- [x] WHEN the texts are written again THEN slide 1 SHALL keep what it showed: the photo, another one, or none.
- [x] WHEN nobody confirmed the rights, or the name belongs to another company or is no longer kept, THEN the API SHALL refuse it with a code and store nothing.
- [x] WHEN the choice is sent for the personal studio THEN the API SHALL refuse it with a code.
- [x] The field SHALL work at phone width, by keyboard and in the dark look, in Portuguese and English.
- [ ] Live: a company's carousel is made with a chosen cover on the site.

## Gherkin Scenarios

- `backend/tests/features/company_cover_choice_ae0815.feature`
- `frontend/tests/features/company-cover-choice-ae0815.feature`

## Implementation Plan

- The company's folder of waiting photos and its routes, the stored choice, the look of slide 1, the pictures that are not made, the form.

## Decision Log

- 2027-01-01: the choice is an optional value of the stored profile, like the pictures, so no column and no one-shot on deploy are needed.
- 2027-01-01: all designs take a photo on slide 1, also those of scenes: checked by making the files of each. So no design refuses the choice.
- 2027-01-01: the routes have the addresses of the editor with `new-cover` in the place of the carousel. They lie under `/api/carousels`, which a company's people already reach, so the list of their paths is unchanged.

## Progress Log

- 2027-01-01: built and looked at in a browser with placeholder photos.

## Files Touched

- `backend/src/rag_backend/api/routes/carousels/`: `company_cover.py`, `crud.py`, and the shared parts of the editor's photo routes
- `backend/src/rag_backend/application/services/carousel/`: `chosen_cover.py`, `image_artwork.py` and the callers
- `backend/src/rag_backend/modules/business_profile/`: the stored choice and its refusals
- `backend/src/rag_backend/modules/slide_editor/application/`: `cover_shelf.py`, `pictures.py`
- `frontend/src/app/dashboard/create/company/`: the field
- `frontend/src/modules/slide-editor/`: the dialog, and small changes to the parts it reuses

## Test Evidence

- See `.agent/reports/AE-0815.dev-summary.md`.
