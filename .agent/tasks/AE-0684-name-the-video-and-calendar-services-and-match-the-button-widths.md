# AE-0684 — Name the video and calendar services and match the button widths

Status: Dev Complete
Tier: T1
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/site-booking-privacy
Parent: AE-0670
Created: 2026-12-23
Updated: 2026-12-23

## Goal

The privacy policy is complete before online booking opens, and buttons next to each other have one width.

## Problem

- Calls take place on Cal.com's video service and bookings are copied to Google Calendar. The policy says neither.
- On a desktop the homepage's two buttons are 160 and 252 px wide. `/book` gets the same pair once the scheduler link is set.

## Scope

- Two approved sentences in the booking section of the policy, in English and Portuguese.
- One width for the two buttons on the homepage and on `/book`; stacked where they do not fit side by side.

## Non-Goals

- The new homepage, menu and footer (AE-0674).

## Acceptance Criteria

- [x] WHEN a visitor reads the policy in either language THE booking section SHALL name the video service and the calendar copy.
- [x] WHEN two buttons are next to each other THE buttons SHALL have the same width and height, without wrapping or sideways scrolling.

## Gherkin Scenarios

See `frontend/tests/features/public-privacy-page.feature` and `frontend/tests/features/approved-site-copy-ae0683.feature` (`@AE-0684`).

## Affected Areas

- [x] Frontend
- [x] Tests

## Dependencies

- Blocks: AE-0674. `SCHEDULER_URL` is set only when this is merged.

## Progress Log

### 2026-12-23

Texts, styles and tests written. Full frontend gates and browser suite green.

## Files Touched

- `frontend/src/app/globals.css`, `frontend/src/app/(public)/(marketing)/`
- `frontend/src/i18n/locales/en.json`, `pt.json`
- `frontend/tests/`

## Test Evidence

`.agent/reports/AE-0684.dev-summary.md`

## QA Report

No external QA run (see the dev summary).

## Blockers

None.
