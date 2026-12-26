# AE-0723 — No false warning when a finish is asked again after a reload

Status: Review
Tier: T1
Priority: Medium
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: fix/ae-0723-finish-after-reload
Created: 2026-12-26
Updated: 2026-12-26

## Goal

The editor never says that changes are lost when nothing is lost.

## Problem

A person who loads the page again while the files are being made sees "All changes saved" and can finish again. The answer is "Someone else changed these slides. Your last changes are not saved." Nobody else changed them, and everything was saved: the page only held the state of before the first finish. The page also does not say that files are still being made.

Three smaller ones: the open menu on a phone covers the first letters of the studio's name; the page with the public carousels has no name of the site in its title; an unknown carousel in the studio shows the public not-found page, whose link leaves the studio.

## Scope

- A finish refused because the slides changed shows the slides as they are now and says so.
- While files are waiting to be made the editor says it and looks again every few seconds.
- The three smaller ones.

## Non-Goals

- A save refused because someone else saved first: it still asks which texts to keep.
- `/privacy`: its article is marked as English; the page around it is in the visitor's language.
- `/chat`: a signed-in person goes to the dashboard chat on purpose.

## Acceptance Criteria

- [x] WHEN a finish is refused because the slides changed THE editor SHALL show the slides as they are now, without a warning about unsaved changes.
- [x] WHILE saved slides wait to be made into files THE editor SHALL say so, and SHALL stop when the files are ready.
- [x] WHEN the menu is open below the wide layout THE name of the studio SHALL be readable.
- [x] WHEN an unknown carousel is opened THE studio SHALL say so inside the studio, in the title too.
- [x] THE title of the public carousels SHALL end with the name of the site.

## Gherkin Scenarios

- `frontend/tests/features/finish-after-reload-ae0723.feature`

## QA Checklist

- [x] Frontend gates
- [ ] After the deploy: reload during a finish

## Progress Log

- 2026-12-26: found by the testers on a test copy.
