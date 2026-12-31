# AE-0822 — The echo design

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0822-eco-design
Created: 2026-12-31
Updated: 2026-12-31

## Goal

A new carousel, of the personal studio or of any company, can be drawn with pure lettering: a hill line through all slides, a word that echoes along it, and narrow letters that stand on it.

## Problem

Every design family so far leans on a picture or on numbers. A carousel with one strong idea and no picture has no design of its own.

## Scope

- One folder and its registration, as in `docs/guides/slide-design-families.md`.
- Fixed rules that pick the echoed word, the statement and a rule that is over from the slide's own words, in Portuguese and English.
- The accent colour of a company as it was given (`Brand.own`), next to the derived ones.
- A picture for the create form.

## Non-Goals

- Changes to the drawing of the other families.
- A model call, a change of prompts or words that the slide does not have.
- A database migration.

## Acceptance Criteria

- [x] WHEN a carousel has five to ten slides THEN the hill line SHALL go on from each slide into the next one.
- [x] WHEN a title has a word the slide says again THEN that whole word SHALL echo, and WHEN the word would say something else alone THEN nothing SHALL echo.
- [x] WHEN a text says that a named rule is repealed THEN the rule SHALL be struck out, and WHEN it is denied, planned, partial or only named THEN nothing SHALL be struck out.
- [x] WHEN a company gave a main and an accent colour that can be read together THEN both SHALL be used exactly as they are.
- [x] WHEN the texts are as long as allowed, in Portuguese or English, with three or four points, with or without a picture THEN every text SHALL fit, be readable and stay on the page.
- [x] WHEN a slide has the words of somebody else THEN they SHALL stand between quotation marks, and marks they already have SHALL NOT be doubled.
- [x] WHEN the last slide is drawn THEN it SHALL be signed by the identity of the carousel, with missing parts left out.
- [x] WHEN the create form is open THEN the design SHALL be offered with a picture of its slides.
- [x] WHEN the same carousel is drawn twice THEN both drawings SHALL be the same.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/eco_design_ae0822.feature`
- The scenarios of `slide_design_families_ae0792.feature` and `company_slide_designs_ae0805.feature` run for every registered design.

## Implementation Plan

- After AE-0805.

## Decision Log

- 2026-12-31: the words are picked by rules and lists, not by a model, so that preview and files always agree. In doubt nothing is echoed.
- 2026-12-31: only a rule (a law, an article, a clause) can be struck out, and only after a verb that ends it.
- 2026-12-31: a company's accent is used as it was given. The other families keep their derived colours, so they are drawn as before.

## Progress Log

- 2026-12-31: built, and looked at with twelve carousels made by the real exporter.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/eco/`
- `backend/src/rag_backend/application/services/carousel_template/families/` (`spoken.py`, `brand.py`, `type_fit.py`, `kit.py`, `registry.py`, `widths/`)
- `backend/src/rag_backend/domain/slide_fonts.py`, `backend/src/rag_backend/domain/constants/visual_templates.py`
- `frontend/src/constants/slide-designs.ts`, `frontend/src/i18n/locales/`, `frontend/public/slide-designs/eco.webp`
- `docs/guides/slide-design-families.md`

## Test Evidence

See `.agent/reports/AE-0822.dev-summary.md`.
