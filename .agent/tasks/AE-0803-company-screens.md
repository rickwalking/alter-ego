# AE-0803 — The screens to invite, limit and set up a company

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0801-companies-from-the-studio
Created: 2026-12-29
Updated: 2026-12-29

## Goal

The owner does all of it in the dashboard, and an invited person on one page.

## Problem

There was no screen for companies.

## Scope

- Companies, limits, invitation, the page of the link and the settings of a studio, in both languages.
- What a person reads when something is used up or the company is paused.

## Non-Goals

- A page to sign up without an invitation.

## Acceptance Criteria

- [x] WHEN the owner opens the companies THEN each one SHALL show what it used of its limits.
- [x] WHEN the owner invites somebody THEN the link SHALL be shown once and can be copied.
- [x] WHEN the person sets the studio up THEN they SHALL be signed in and see where carousels are made.
- [x] WHEN a link does not work THEN the page SHALL say to ask for another one.
- [x] WHEN a limit is reached THEN the person SHALL read which one and when they can go on.
- [x] WHEN the company is paused THEN its people SHALL read that it is paused.
- [x] WHEN a phone is used THEN no page SHALL be wider than the screen, and texts SHALL have a contrast of at least 4.5 to 1.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `frontend/tests/features/company-screens-ae0803.feature`

## Implementation Plan

- One module, `studio-companies`, with the screens the owner approved.

## Decision Log

- 2026-12-29: the code of the invitation follows `#` in the address, so no log holds it.

## Progress Log

- 2026-12-29: built with tests, then the whole way from the invitation to the pause was tried in a browser.

## Files Touched

- `frontend/src/modules/studio-companies/`
- `frontend/src/app/convite/`
- `frontend/src/app/(admin)/admin/companies/`
- `frontend/src/middleware.ts`

## Test Evidence

See `.agent/reports/AE-0803.dev-summary.md`.
