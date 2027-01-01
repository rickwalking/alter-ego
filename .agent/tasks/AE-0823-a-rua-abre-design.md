# AE-0823 — The street that opens

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0823-a-rua-abre
Created: 2026-12-31
Updated: 2026-12-31

## Goal

A carousel of any studio and any subject can be drawn as one street of shops, with a closed shop first and an open street last.

## Problem

A hand-made example of this look was approved, but it was made for one carousel, one company and one subject.

## Scope

- The design family `a_rua_abre`, for the personal studio and every company.
- A set of things for shop windows, with a word look-up that starts from the shared words of AE-0821.
- A picture and texts for the create form.

## Non-Goals

- Drawings or shop names made by a model, or any change of a prompt.
- Changing the design of a carousel that exists.
- A database migration.

## Dependencies

- AE-0821: the shared drawings and words, and families that draw every slide.

## Acceptance Criteria

- [x] WHEN a carousel has five, seven or ten slides (the most there can be) THEN the street SHALL go on over every edge.
- [x] WHEN a company has a dark and a loud colour that can be read THEN both SHALL be drawn exactly as given.
- [x] WHEN the texts name a trade or a subject THEN its shops SHALL be drawn; otherwise quiet things, never food or drink.
- [x] WHEN the carousel is drawn in Portuguese or in English THEN the shops SHALL be the same, and the plates in its language.
- [x] The street SHALL say nothing that is not in the texts, but "closed" and "open".
- [x] WHEN the texts are as long as allowed, with three or four points, with or without a photo THEN every text SHALL fit and be readable.
- [x] WHEN this design is chosen THEN no picture SHALL be generated, and a photo a person chose SHALL be shown.
- [x] WHEN another design draws a carousel THEN its slides SHALL stay byte for byte as they were.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/a_rua_abre_ae0823.feature`
- The scenarios of `slide_design_families_ae0792.feature` and `company_slide_designs_ae0805.feature` run for every registered design.

## Implementation Plan

- One folder for the family with its things, and its registration as in `docs/guides/slide-design-families.md`.

## Decision Log

- 2026-12-31: no invented shop names or notes. The note on the first shop is the text of the slide.
- 2026-12-31: a word that names a thing wins over the subject of the carousel, and no trade comes twice while others are left.
- 2026-12-31: no coins, meters or rows of equal things, because a reader takes them for a number.
- 2026-12-31: very long texts take the place of the things; no text is made smaller than 34.

## Progress Log

- 2026-12-31: built, and twelve carousels looked at slide by slide.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/a_rua_abre/`
- `backend/src/rag_backend/domain/constants/visual_templates.py`
- `backend/src/rag_backend/domain/slide_fonts.py`
- `frontend/src/constants/slide-designs.ts`

## Test Evidence

See `.agent/reports/AE-0823.dev-summary.md`.
