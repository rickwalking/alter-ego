# AE-0791 — Slide design families

Status: In Development
Tier: T3
Priority: High
Type: Epic
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0792-cartaz-de-feira
Created: 2026-12-29
Updated: 2026-12-29

## Goal

A person can pick between designs that differ in composition, lettering and colour, not only in theme.

## Problem

Every carousel has the same anatomy, whatever its subject.

## Scope

- AE-0792: the shared part and the street-market poster design.
- AE-0793: the wall of numbers design.
- AE-0794: the film subtitle design.
- AE-0804: the same designs for companies, in their colours.
- Four more designs follow in tickets of their own.

## Non-Goals

- Changing carousels that exist or the default design of any studio.
- Changing the design of a carousel after it was created.

## Acceptance Criteria

- [ ] WHEN a design is chosen at creation THEN preview and files SHALL be drawn with it.
- [ ] WHEN none is chosen THEN the slides SHALL stay exactly as they were.
- [ ] WHEN a design is added THEN it SHALL need one folder and its registration, as the guide describes.

## Gherkin Scenarios

- `backend/tests/features/slide_design_families_ae0792.feature`

## Implementation Plan

- The shared part with the first design, then one ticket per design.

## Decision Log

- 2026-12-29: the choice is stored on the carousel (ADR-0040).

## Progress Log

- 2026-12-29: AE-0792 built.

## Files Touched

- See the tickets of each design.

## Test Evidence

See the tickets of each design.
