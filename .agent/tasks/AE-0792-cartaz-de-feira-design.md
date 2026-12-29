# AE-0792 — Design families and the street-market poster

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0792-cartaz-de-feira
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A new carousel of the personal studio can be drawn as a hand-painted street-market poster, on a base that further designs plug into.

## Problem

The template belongs to the profile of the studio, so every carousel looks the same.

## Scope

- A nullable design name on the carousel, chosen in the create form with a small picture.
- A contract and shared parts for design families, with a guide.
- The first family: cover, text, list, numbers, quote and closing slide, in several compositions.
- Two fonts offered by name.

## Non-Goals

- Changing carousels that exist, companies or the default design.
- Changing the design of a carousel after it was created.
- The limits of the texts.

## Acceptance Criteria

- [x] WHEN no design is chosen THEN the slides SHALL stay exactly as they were.
- [x] WHEN a design is chosen for a company THEN the API SHALL refuse it.
- [x] WHEN the texts are as long as allowed, in Portuguese or English, with three or four points, with or without a picture THEN every text SHALL fit, be readable and stay on the page.
- [x] WHEN a person edits a text, moves a part, colours an item or styles the picture THEN preview and files SHALL agree.
- [x] WHEN the last slide is drawn THEN it SHALL be signed by the identity of the carousel, with missing parts left out.
- [x] WHEN the create form is open THEN the design SHALL be offered with a picture of its slides.
- [x] WHEN a list has a text of more than 500 letters THEN every text SHALL stay on its panel, and one that cannot fit SHALL be named.
- [x] WHEN a slide names its source THEN every composition SHALL have a place for it.
- [ ] WHEN #501 is on main too THEN the source SHALL be seen on every slide that has one (join note in ADR-0040).
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/slide_design_families_ae0792.feature`
- `frontend/tests/features/create-design-family-ae0792.feature`

## Implementation Plan

- A family draws the inside of a slide; page, fonts, editor attributes and checks are shared.
- Type sizes come from measured letter widths, so preview and file are one page.

## Decision Log

- 2026-12-29: a name on the carousel instead of a profile per look (ADR-0040).
- 2026-12-29: the column is added by the existing one-time step of the deploy.

## Progress Log

- 2026-12-29: built; slides rendered and compared in both languages.

- 2026-12-29: tried in the browser with a real carousel; long texts over a list ran out of their panel. Fixed, with that
  carousel among the test cases.
- 2026-12-29: join note for #501: a family draws the source itself. `nodes/design.py` keeps `source_line` empty only when
  `drawn_template(project) == TEMPLATE_ETIQUETA`.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/`
- `backend/src/rag_backend/infrastructure/external/playwright_family.py`
- `frontend/src/app/dashboard/create/`
- `docs/guides/slide-design-families.md`

## Test Evidence

See `.agent/reports/AE-0792.dev-summary.md`.
