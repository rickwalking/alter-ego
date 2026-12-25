# AE-0694 — Show the carousels in the main menu and on the homepage

Status: Dev Complete
Tier: T2
Priority: Medium
Type: Feature
Area: Frontend
Owner: Claude
Branch: feat/ae-0694-carousels-in-menu
Parent: AE-0670
Created: 2026-12-24
Updated: 2026-12-24

## Goal

Visitors reach the published carousels from the menu of every public page and from the homepage.

## Problem

The carousels page is linked only from the footer, where few visitors see it.

## Scope

- A "Carousels" / "Carrosséis" link right before Blog, in the menu bar and in the phone menu.
- A homepage section right after my own projects: the three latest public carousels as the cards of the carousels page, and a link to all of them.
- Six links that fit in both languages at 1024, 1280 and 1440 px, and in the phone menu at 375 px.

## Non-Goals

- Blog stays as it is.
- Smaller versions of the cover images: the backend serves one size.

## Acceptance Criteria

- [x] WHEN the menu of a public page is shown THE carousels link SHALL come right before Blog and open the carousels page.
- [x] WHEN the page is 1024, 1280 or 1440 px wide THE menu bar SHALL stay on one line without overflow, in both languages.
- [x] WHEN the phone menu is opened at 375 px THE six links SHALL be visible without overflow, in both languages.
- [x] WHEN the homepage opens THE three latest carousels SHALL be shown in the order of the carousels page, each with a link to its page.
- [x] WHEN the carousel feed is empty, slow or down THE homepage SHALL render within 3 seconds without the section and with everything else.
- [x] WHEN the homepage loads THE covers SHALL load only near the screen, into a place kept for them.
- [x] WHEN the homepage is 375 px wide THE section SHALL not overflow sideways.

Scenarios: `frontend/tests/features/latest-carousels-on-homepage-ae0694.feature` and `frontend/tests/features/carousels-in-menu-ae0694.feature`.

## Repro Steps

1. Open any public page: the menu has no link to the carousels, and the homepage shows none.

## Affected Areas

- [ ] Backend
- [x] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-24

Ticket created at the owner's request.

## Files Touched

- `frontend/playwright.config.ts`
- `frontend/playwright.resilience.config.ts`
- `frontend/src/app/(public)/(marketing)/home-view.test.tsx`
- `frontend/src/app/(public)/(marketing)/home-view.tsx`
- `frontend/src/app/(public)/(marketing)/marketing-latest-carousels-data.ts`
- `frontend/src/app/(public)/(marketing)/marketing-latest-carousels.test.tsx`
- `frontend/src/app/(public)/(marketing)/marketing-latest-carousels.tsx`
- `frontend/src/app/(public)/(marketing)/marketing-latest-posts-data.ts`
- `frontend/src/app/(public)/(marketing)/types.ts`
- `frontend/src/app/(public)/carousels/(list)/page.tsx`
- `frontend/src/app/(public)/carousels/carousel-card-labels.ts`
- `frontend/src/app/(public)/carousels/carousel-card.tsx`
- `frontend/src/components/layout/public-header.test.tsx`
- `frontend/src/components/layout/public-header.tsx`
- `frontend/src/constants/server-fetch.ts`
- `frontend/src/i18n/locales/en.json`
- `frontend/src/i18n/locales/pt.json`
- `frontend/tests/e2e/helpers/fake-backend.ts`
- `frontend/tests/e2e/latest-carousels.spec.ts`
- `frontend/tests/e2e/launch-homepage.spec.ts`
- `frontend/tests/e2e/public-menu.spec.ts`
- `frontend/tests/features/carousels-in-menu-ae0694.feature`
- `frontend/tests/features/latest-carousels-on-homepage-ae0694.feature`
- `frontend/tests/features/launch-homepage-ae0674.feature`

## Test Evidence

Full frontend gates: 18 pass, 0 fail, mutation in CI only. Browser suite: 210 of 210. See `.agent/reports/AE-0694.dev-summary.md`.

## QA Report

External review: WARN, one test gap, fixed. See `.agent/reports/AE-0694.qa.md`.

## Blockers

None.
