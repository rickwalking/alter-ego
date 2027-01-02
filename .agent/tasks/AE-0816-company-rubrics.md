# AE-0816 — A company's own quality rubrics, and the choice of one for a carousel

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full Stack
Owner: Unassigned
Branch: feat/ae-0816-company-rubrics
Created: 2027-01-01
Updated: 2027-01-01

## Goal

The people of a company list, add, copy, change and remove rubrics of their own, and choose one when they create a carousel. Without a choice the studio's rubric counts, as before.

## Problem

Every company is scored by the one rubric its studio starts with. And whose a rubric is was read from its name, which is no safe separation once people write names freely.

## Scope

- The rubrics page in every company studio, and the field in the create form.
- A table that says which company a rubric belongs to. A row in it is never judged by its name.
- Carousels keep the criteria they were created with, also after a change or a removal.
- Limits: 20 rubrics for each company, 12 criteria for each rubric, and a length for each text.
- The texts of a rubric reach the model as data.
- The editor: taking a chosen cover photo off says what is left when no picture was made for the slide.

## Non-Goals

- A knowledge base, social accounts.
- Any change to the legal and insurance rules, the insurer's approval or the voice score of 70.
- A company trying a rubric on a text before it is used.

## Acceptance Criteria

- [x] WHEN a person of a company lists, adds, changes or removes rubrics THEN only those of that company SHALL be touched, and the studio's SHALL be first and fixed.
- [x] WHEN an id belongs to another company or to the owner THEN the answer SHALL be the one for an unknown id.
- [x] WHEN a rubric has the name of the owner's or of another company's THEN no studio SHALL get the wrong one.
- [x] WHEN a used rubric is changed or removed THEN earlier carousels SHALL keep their criteria.
- [x] WHEN a rubric asks for the easiest score THEN the locked rules and the voice score SHALL still refuse.
- [x] WHEN a carousel is created without a choice THEN nothing SHALL be sent or stored that was not before.
- [x] The pages SHALL work at phone width, in the light and the dark look, in Portuguese and English.
- [ ] Live: a company adds a rubric on the site and a carousel is scored by it.

## Gherkin Scenarios

- `backend/tests/features/company_rubrics_ae0816.feature`
- `backend/tests/features/company_cover_choice_ae0815.feature` (one scenario added)
- `frontend/tests/features/company-rubrics-ae0816.feature`

## Implementation Plan

- The table, the service and its routes, the lookups that no longer trust a name, the page, the field, the editor's button.

## Decision Log

- 2027-01-01: a new table and not a column, because the start of the backend creates tables and never columns.
- 2027-01-01: the routes lie under `/api/business-profile`, which a company's people already reach. The list of their paths is unchanged, and `/api/rubrics` stays closed to them.
- 2027-01-01: every person of a company may change its rubrics, because a company has one role, the editor. An administrator who works in the company may too.
- 2027-01-01: a used rubric is never changed in place: the change is a new row and the old one is no longer offered.

## Progress Log

- 2027-01-01: built, and looked at in a browser with made-up rubrics.

## Files Touched

- `backend/src/rag_backend/modules/studio_companies/`: `rubrics.py`, `infrastructure/rubric_rows.py`, `api/rubric_router.py`
- `backend/src/rag_backend/modules/business_profile/`, `modules/editorial/infrastructure/carousel_rubric_acl.py`, `api/routes/rubrics.py`: whose a rubric is
- `backend/src/rag_backend/modules/slide_editor/application/drawing.py`: the slides without a picture of their own
- `backend/alembic/versions/c5e8a2d7f940_company_rubrics.py`
- `frontend/src/app/dashboard/rubrics/`, `frontend/src/app/dashboard/create/company/`
- `frontend/src/modules/slide-editor/`: `components/picture-picker.tsx`, `lib/pictures.ts`, `lib/drawing.ts`

## Test Evidence

- See `.agent/reports/AE-0816.dev-summary.md`.
