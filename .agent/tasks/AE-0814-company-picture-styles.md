# AE-0814 — Generated pictures in a chosen style for a company's carousel

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full Stack
Owner: Unassigned
Branch: feat/ae-0814-company-picture-styles
Created: 2027-01-01
Updated: 2027-01-01

## Goal

In every company studio, the create form lets a person choose between the design's own drawings and generated pictures in one of the predefined styles, and the choice reaches the slides.

## Problem

Only the personal studio gets generated pictures. A company's slides always show the drawings of its design, and the form sends a fixed style that nothing uses.

## Scope

- The choice at creation, kept in the profile that is stored with the carousel. Nothing is stored without it.
- Which slides get a picture: those a design has a place for. The company's own design prints it where it would draw an object, so a list and the last slide get none.
- The pictures are asked for in the colours of the company.
- The editor: another picture, a new one, the filters, and back to the drawing.
- A refusal with a code in the personal studio and for a design that draws every slide itself.

## Non-Goals

- A cover with a person or a picture from elsewhere, rubrics, a knowledge base, social accounts.
- Changing the style of a carousel that exists.
- New limits.

## Acceptance Criteria

- [x] WHEN a person of a company creates a carousel without the choice THEN what is stored and the page SHALL be what they were before.
- [x] WHEN generated pictures are chosen THEN each slide with a place for one SHALL get one in that style, and no other slide.
- [x] WHEN a picture is missing THEN the slide SHALL show its drawing and the editor and the final review SHALL name it.
- [x] WHEN a person chose a picture or prefers the drawing in the editor THEN the slide SHALL show that.
- [x] WHEN the choice is sent for the personal studio, or generated pictures for a design of scenes, THEN the API SHALL refuse it with a code.
- [x] The field SHALL work at phone width, by keyboard and in the dark look, in Portuguese and English.
- [ ] Live: a company's carousel is made with generated pictures on the site.

## Gherkin Scenarios

- `backend/tests/features/company_picture_styles_ae0814.feature`
- `frontend/tests/features/company-picture-styles-ae0814.feature`

## Implementation Plan

- Profile and refusal codes, the rule of who gets a picture, the print, the colours, the editor, the form.

## Decision Log

- 2027-01-01: the choice is an optional value of the stored profile, left out when absent, so no column and no one-shot on deploy are needed.
- 2027-01-01: the pictures of a new carousel count as the carousel, as in the personal studio; only pictures asked for in the editor count towards the company's pictures of the day.

## Progress Log

- 2027-01-01: built and looked at in a browser with placeholder pictures.

## Files Touched

- `backend/src/rag_backend/modules/business_profile/`: the choice, its refusals and the stored value
- `backend/src/rag_backend/application/services/carousel/`: `image_artwork.py`, `company_theme.py` and the callers
- `backend/src/rag_backend/application/services/carousel_template/etiqueta/`: the print
- `backend/src/rag_backend/modules/slide_editor/`: the missing picture and the refusal
- `frontend/src/app/dashboard/create/company/`: the field
- `frontend/src/modules/slide-editor/`: the controls

## Test Evidence

- See `.agent/reports/AE-0814.dev-summary.md`.
