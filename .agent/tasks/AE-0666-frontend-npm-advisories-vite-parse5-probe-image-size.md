# AE-0666 — Frontend: clear the new npm audit advisories (vite, parse5, probe-image-size)

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Frontend
Owner: Claude — found while shipping the business profile registry (AE-0647)
Branch: fix/ae-0666-frontend-advisories
Created: 2026-12-22
Updated: 2026-12-22

## Goal

`frontend:security` (`npm audit --audit-level=high`) passes again, so pull requests that touch frontend-scoped paths can go green.

## Problem

New advisories fail the audit on `main` with no change to the frontend:
- CRITICAL vite 7.0.0 to 7.3.7 (GHSA-p4f5-76q4-ffq7), patched in 7.3.8.
- HIGH parse5 >=7.0.0 <8.1.1 (GHSA-wp8c-jm64-5g84), patched in 8.1.1; comes from the test-only `jsdom` 26.
- HIGH probe-image-size <=7.4.0 (GHSA-gvwc-5hr5-44p8), patched in 7.5.0; comes from the Storybook Next.js plugin.

## Scope

- `overrides` in `frontend/package.json`: vite ^7.3.8, probe-image-size ^7.5.0, and parse5 ^8.1.1 under `jsdom`.
- The matching `frontend/package-lock.json` entries.
- The auth baseline end-to-end job runs on `ubuntu-24.04`: `ubuntu-latest` became 26.04, which Playwright 1.59 has no browsers for, so the job failed before running any test.

## Non-Goals

- Upgrading jsdom to a new major version.
- Upgrading Playwright.
- Any audit ignore list, lowered audit level or skip.

## Acceptance Criteria

- [x] WHEN `npm audit --audit-level=high` runs THE SYSTEM SHALL report no high or critical advisory.
- [x] WHEN the frontend unit tests, type check, lint and production build run THE SYSTEM SHALL pass with the patched packages.

## Repro Steps

1. On `main`, run `cd frontend && npm ci && npm audit --audit-level=high`.
2. It exits non-zero with the three advisories above.

## Affected Areas

- [ ] Backend
- [x] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-22

Ticket created and overrides bumped. No public or user-visible behavior change, so no `.feature` file: the audit gate is the regression check (it failed before the bump and passes after). Reviewer sign-off on that classification is pending.

## Files Touched

- `frontend/package.json`
- `frontend/package-lock.json`
- `.github/workflows/frontend-quality-gates.yml`

## Test Evidence

- `frontend:security`: PASS.
- `frontend:test`: PASS, 3561 tests in 438 files.
- `frontend:typecheck`, `frontend:lint`, `frontend:format`: PASS.
- `frontend:build`: PASS.
- component-types, dead-code, dead-files, duplication, duplication-tests, gherkin-refs, integrity, legacy-guard, legacy-inventory and schema-drift gates: PASS.
- `frontend:mutation`: CI only.

## QA Report

Pending.

## Blockers

None.
