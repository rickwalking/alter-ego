# AE-0805 — The new slide designs for companies

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0804-designs-for-companies
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A company can draw a new carousel with a design family, in its own colours and with its own signature.

## Problem

The API refused a design family on a company's carousel, and the families only knew their own colours.

## Scope

- The design field in a company's create form, with the usual design first and chosen.
- Colours, logo, name, notice and photo rules from the profile stored with the carousel.
- Editor, preview, export, final review and autopilot with such a carousel.

## Non-Goals

- Changing the design of a carousel that exists.
- Generated pictures for companies.
- A check for generic visuals on the families.

## Acceptance Criteria

- [x] WHEN a person of a company picks a family THEN the carousel SHALL keep it and be drawn with it.
- [x] WHEN none is picked THEN the slides SHALL stay byte for byte as they were.
- [x] WHEN a family draws a company's carousel THEN colours, logo, name and account SHALL be the company's on every slide, in both languages, and nothing of the owner SHALL show.
- [x] WHEN the usual design shows a notice or a source THEN the family SHALL show it.
- [x] WHEN the colours are very light, very dark, saturated or grey, the name is long or the logo missing THEN every text SHALL fit and be readable.
- [x] WHEN a company is new to the code THEN the families SHALL draw it from its profile, without a deploy.
- [x] WHEN a name is not registered THEN the API SHALL refuse it.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/company_slide_designs_ae0805.feature`
- `frontend/tests/features/company-create-design-ae0805.feature`

## Implementation Plan

- After AE-0794, on top of its branch.

## Decision Log

- 2026-12-29: the colours are picked by lightness and strength, not by their names, so any profile works (ADR-0040).
- 2026-12-29: a photo is made darker for a company than in the film design's own colours, because not every colour is as light as its yellow.

## Progress Log

- 2026-12-29: built on top of AE-0794.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/`
- `frontend/src/app/dashboard/create/company/`

## Test Evidence

See `.agent/reports/AE-0805.dev-summary.md`.
