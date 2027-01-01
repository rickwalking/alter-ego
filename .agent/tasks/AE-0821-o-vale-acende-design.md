# AE-0821 — The valley that lights up

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0821-o-vale-acende
Created: 2026-12-31
Updated: 2026-12-31

## Goal

A carousel of any studio and any subject can be drawn as one valley at dusk that lights up slide by slide.

## Problem

A hand-made example of this look is far better than the designs a studio has, but it was made for one carousel, one company
and one subject.

## Scope

- The design family `o_vale_acende`, for the personal studio and every company.
- A shared, closed set of drawings with a word look-up, which the next drawn family can use too.
- A picture and texts for the create form.

## Non-Goals

- Drawings made by a model, or any change of a prompt.
- Changing the design of a carousel that exists.
- A database migration.

## Acceptance Criteria

- [x] WHEN a carousel has five, seven or ten slides THEN the hills SHALL go on over every edge, from dusk to dawn.
- [x] WHEN a company has a dark and a loud colour that can be read THEN both SHALL be drawn exactly as given.
- [x] WHEN the texts name a subject the set knows THEN its buildings SHALL be drawn; otherwise homes under a clear sky.
- [x] WHEN no text speaks of rain or water THEN no rain and no flood SHALL be drawn.
- [x] WHEN the carousel is drawn in Portuguese, in English, in the preview or in the files THEN the drawing SHALL be the same.
- [x] WHEN the texts are as long as allowed, with three or four points, with or without a photo THEN every text SHALL fit and be readable.
- [x] WHEN this design is chosen THEN no picture SHALL be generated, and a photo a person chose SHALL be shown.
- [x] WHEN another design draws a carousel THEN its slides SHALL stay byte for byte as they were.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/o_vale_acende_ae0821.feature`
- The scenarios of `slide_design_families_ae0792.feature` and `company_slide_designs_ae0805.feature` run for every registered design.

## Implementation Plan

- One folder for the drawings, one for the family, and its registration as in `docs/guides/slide-design-families.md`.

## Decision Log

- 2026-12-31: words choose the drawing, not a model: the same texts must give the same drawing in both languages and in the files.
- 2026-12-31: every slide carries its first texts, so the English version does not choose for itself.
- 2026-12-31: the icons of the points are not used for the choice, because they are too general.
- 2026-12-31: the last slide is always clear and light, also when the carousel is about rain.

## Progress Log

- 2026-12-31: built, and nine carousels looked at slide by slide.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/scenery/`
- `backend/src/rag_backend/application/services/carousel_template/families/o_vale_acende/`
- `backend/src/rag_backend/application/services/carousel/types.py`
- `frontend/src/constants/slide-designs.ts`

## Test Evidence

See `.agent/reports/AE-0821.dev-summary.md`.
