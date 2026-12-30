# AE-0800 — A dark look for every company studio

Status: Review
Tier: T2
Priority: Medium
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0800-dark-mode-for-companies
Created: 2026-12-29
Updated: 2026-12-29

## Goal

Everybody who works in a company's studio can choose a light or a dark look, for every company there is or will be.

## Problem

A company's studio is light only. The personal studio is dark already and needs no choice.

## Scope

- A switch with light, dark and automatic, in the side menu and on the sign-in page of a company.
- The choice is kept in the browser and known to the server, so a page never starts in the wrong colors.
- Automatic follows the device.

## Non-Goals

- The personal studio and site.
- The slides: they keep the company's colors.
- Keeping the choice with the account, on every device.

## Acceptance Criteria

- [x] WHEN a person chooses dark THEN the page SHALL change at once, without loading again.
- [x] WHEN they open a page later THEN it SHALL have that look from the first moment.
- [x] WHEN they choose automatic THEN the studio SHALL follow the device.
- [x] WHEN nobody chose THEN the studio SHALL be light, as before.
- [x] WHEN dark is on THEN texts, marks and buttons SHALL have a contrast of at least 4.5 to 1.
- [x] WHEN the personal studio opens THEN it SHALL look as before and show no switch.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `frontend/tests/features/company-dark-mode-ae0800.feature`

## Implementation Plan

- A second set of values for the tokens of the company theme; no page has colors of its own.

## Decision Log

- 2026-12-29: light stays the look until somebody chooses, so no company sees a change it did not ask for.
- 2026-12-29: a cookie instead of the account, because the sign-in page needs the choice too.

## Progress Log

- 2026-12-29: built with tests and looked at in a browser: sign-in, create, a carousel, board, personas and the editor.

## Files Touched

- `frontend/src/app/globals.css`
- `frontend/src/app/layout.tsx`
- `frontend/src/components/appearance-switch.tsx`
- `frontend/src/lib/use-appearance.ts`

## Test Evidence

See `.agent/reports/AE-0800.dev-summary.md`.
