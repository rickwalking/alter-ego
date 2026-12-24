# AE-0690 — Replace the default site icon

Status: Dev Complete
Tier: T1
Priority: Medium
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0690-site-icon
Parent: AE-0670
Created: 2026-12-23
Updated: 2026-12-23

## Goal

The browser tab shows the site's own mark.

## Problem

`favicon.ico` is the framework's starter file, on the personal site and on company deployments.

## Scope

- The P mark of the site header as tab icon and home screen icon.
- A neutral icon for company deployments, which do not serve the personal files.

## Non-Goals

- An icon per company. Link preview images (AE-0675).

## Acceptance Criteria

- [x] WHEN a page of the personal site opens THE tab SHALL show the P mark, readable at 16 px on light and dark tabs.
- [x] WHEN a company deployment opens THE tab SHALL show the neutral icon and the personal icon files SHALL not be found.

## Gherkin Scenarios

See `frontend/tests/features/site-icon-ae0690.feature`.

## Affected Areas

- [x] Frontend
- [x] Tests

## Dependencies

- Related: AE-0675, AE-0657

## Progress Log

### 2026-12-23

Requested by the owner. Icons, links and tests written. Full frontend gates green.

## Files Touched

- `frontend/public/`, `frontend/src/app/layout.tsx`, `frontend/src/constants/site-metadata.ts`
- `frontend/src/middleware.ts`, `frontend/src/lib/company-routes.ts`

## Test Evidence

`.agent/reports/AE-0690.dev-summary.md`

## QA Report

No external QA run (see the dev summary).

## Blockers

None.
