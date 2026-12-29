# AE-0793 — The wall of numbers design

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0793-parede-de-numeros
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A new carousel can be drawn with numbers so large that they are the picture.

## Problem

The studio needs designs that differ in composition.

## Scope

- One folder and its registration, as in `docs/guides/slide-design-families.md`.
- A picture for the create form.

## Non-Goals

- Changes to the shared part that alter a finished design.

## Acceptance Criteria

- [x] WHEN the texts are as long as allowed, in Portuguese or English, with three or four points, with or without a picture THEN every text SHALL fit, be readable and stay on the page.
- [x] WHEN a person edits a text, moves a part, colours an item or styles the picture THEN preview and files SHALL agree.
- [x] WHEN the last slide is drawn THEN it SHALL be signed by the identity of the carousel, with missing parts left out.
- [x] WHEN the create form is open THEN the design SHALL be offered with a picture of its slides.
- [ ] Seen on the live site.

## Gherkin Scenarios

- The scenarios of `backend/tests/features/slide_design_families_ae0792.feature` run for every registered design. Two of them are only about this one.

## Implementation Plan

- After AE-0792.

## Decision Log

- 2026-12-29: waits until AE-0792 was tried in the browser.
- 2026-12-29: the charts of the cover and of the texts are drawings and say no numbers; a slide of numbers is drawn to scale only where its numbers have the same unit.

## Progress Log

- 2026-12-29: written.
- 2026-12-29: built on top of AE-0792; waits for the browser test.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/parede_de_numeros/`

## Test Evidence

See `.agent/reports/AE-0793.dev-summary.md`.
