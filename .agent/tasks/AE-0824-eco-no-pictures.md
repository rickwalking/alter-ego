# AE-0824 — No generated pictures for the echo design

Status: In Development
Tier: T1
Priority: Medium
Type: Bugfix
Area: Backend
Owner: Unassigned
Branch: fix/ae-0824-eco-no-pictures
Created: 2027-01-01
Updated: 2027-01-01

## Goal

A carousel with the echo design is pure lettering in every studio, and costs no generated pictures.

## Problem

The design is described as lettering only, but in the personal studio a picture is still generated for its slides.

## Scope

- The echo design joins `SCENE_TEMPLATES`, the designs that no picture is generated for.

## Non-Goals

- Changes to the drawing of the design.
- Changes to photos that a person chooses in the editor: they are still shown.

## Acceptance Criteria

- [x] WHEN a carousel has the echo design THEN no slide SHALL ask for a generated picture, in the personal studio and for a company.
- [x] WHEN a person chose a photo in the editor THEN the slide SHALL still show it.

## Gherkin Scenarios

- `backend/tests/features/eco_design_ae0822.feature`: "No picture is generated for a design of pure lettering"

## Implementation Plan

- After AE-0822.

## Decision Log

- 2027-01-01: the same rule as the valley and the street designs.

## Progress Log

- 2027-01-01: built.

## Files Touched

- `backend/src/rag_backend/domain/constants/visual_templates.py`
- `backend/tests/unit/application/test_eco_drawing_ae0822.py`, `backend/tests/features/eco_design_ae0822.feature`
- `frontend/tests/e2e/fixtures/editor/eco-personal.html`

## Test Evidence

- The tests of every registered design family, and the two new ones of the echo design.
