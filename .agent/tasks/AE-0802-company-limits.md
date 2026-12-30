# AE-0802 — The owner sets what each company may use

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Branch: feat/ae-0801-companies-from-the-studio
Created: 2026-12-29
Updated: 2026-12-29

## Goal

The owner sees what each company uses and sets its limits, and a ceiling for all of them.

## Problem

There was one number for every company, in the settings, and it only counted carousels per day.

## Scope

- Limits per company: carousels per day and month, pictures and requests per day, people, autopilot.
- A ceiling for all companies together.
- Pausing a company.

## Non-Goals

- Prices and bills.
- Counting the owner or administrators.

## Acceptance Criteria

- [x] WHEN a limit is reached THEN the next request SHALL be refused with its code and number.
- [x] WHEN requests come at the same time THEN the ceiling SHALL hold.
- [x] WHEN all companies together reach the ceiling THEN every company SHALL be refused.
- [x] WHEN a limit changes THEN it SHALL count from the next request on.
- [x] WHEN a company is paused THEN its people SHALL be refused, nothing SHALL be deleted and the owner SHALL still open it.
- [x] WHEN the autopilot is not allowed THEN turning it on SHALL be refused and turning it off SHALL work.
- [x] WHEN an administrator works in a company THEN nothing SHALL be counted.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/company_limits_ae0802.feature`

## Implementation Plan

- One row per company, day or month and thing, taken with one conditional statement.

## Decision Log

- 2026-12-29: a picture that is asked for counts as a picture and as a request, because it uses both.
- 2026-12-29: today's numbers start again with the deploy; the table of before stays, unused.

## Progress Log

- 2026-12-29: built with tests, then the whole way from the invitation to the pause was tried in a browser.

## Files Touched

- `backend/src/rag_backend/modules/studio_companies/limits.py`
- `backend/src/rag_backend/modules/studio_companies/infrastructure/usage.py`
- `backend/src/rag_backend/api/routes/carousels/`

## Test Evidence

See `.agent/reports/AE-0802.dev-summary.md`.
