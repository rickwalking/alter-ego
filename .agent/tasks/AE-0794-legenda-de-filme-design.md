# AE-0794 — The film subtitle design

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0794-legenda-de-filme
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A new carousel can be drawn with full pictures with the text set like the subtitles of a film.

## Problem

The studio needs designs that differ in composition.

## Scope

- One folder and its registration, as in `docs/guides/slide-design-families.md`.
- A picture for the create form.

## Non-Goals

- Changes to the shared part that alter a finished design.

## Acceptance Criteria

- [ ] WHEN the texts are as long as allowed, in Portuguese or English, with three or four points, with or without a picture THEN every text SHALL fit, be readable and stay on the page.
- [ ] WHEN a person edits a text, moves a part, colours an item or styles the picture THEN preview and files SHALL agree.
- [ ] WHEN the last slide is drawn THEN it SHALL be signed by the identity of the carousel, with missing parts left out.
- [ ] WHEN the create form is open THEN the design SHALL be offered with a picture of its slides.
- [ ] Seen on the live site.

## Gherkin Scenarios

- The scenarios of `backend/tests/features/slide_design_families_ae0792.feature` run for every registered design.

## Implementation Plan

- After AE-0792.

## Decision Log

- 2026-12-29: waits until AE-0792 was tried in the browser.

## Progress Log

- 2026-12-29: written.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/legenda_de_filme/`

## Test Evidence

None yet.
