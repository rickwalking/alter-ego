# AE-0797 — A page that introduces the agents to a beginner

Status: Dev Complete
Tier: T2
Priority: Medium
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0797-meet-the-team
Created: 2026-12-29
Updated: 2026-12-29

## Goal

Someone new to a studio learns in about two minutes who the agents are, what each one does and what they decide
themselves, and then starts a carousel.

## Problem

The agents have names and pictures on every step, but nothing says who they are or how a carousel is made.

## Scope

- A page at `/dashboard/meet-the-team`, reached by one line on the main dashboard page.
- The six agents in the order of the work, with the names of the studio, under the step names of the create page.
- One example carousel that goes from hand to hand, so each step shows what comes out of it.
- The end leads to the create page, and the names can be changed in place.
- The page and the pictures of the agents in every studio, on a company's own site and on the studio's address too.

## Non-Goals

- Remembering who read the page, or hiding the line. No database change.
- Changing what an agent does.

## Acceptance Criteria

- [x] WHEN the page opens THEN the six agents SHALL be introduced in the order of the work, the autopilot last.
- [x] WHEN a studio renamed its agents THEN the page SHALL show those names and no default one.
- [x] WHEN a studio does not publish THEN the last step SHALL speak of files only.
- [x] WHEN the names load, fail or a picture is missing THEN the page SHALL stay readable.
- [x] WHEN a company has no main dashboard page THEN the line SHALL stand on its create page.
- [x] WHEN any studio asks for the page or the pictures THEN they SHALL be served.
- [x] WHEN the names of the agents are opened THEN the card SHALL come into view and take the focus.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `frontend/tests/features/meet-the-team-ae0797.feature`

## Decision Log

- 2026-12-29: the agents speak in the first person, as they do on the steps, so a new name needs no other word changed.
- 2026-12-29: a line without a box and without a "seen" mark: it takes one row and needs nothing stored.
- 2026-12-29: the pictures of the agents were not among the files of a company's own site or of the studio's address, so
  the first letter stood there. They are now.
- 2026-12-29: the pictures of a carousel start alone only when the checks pass. When something holds the texts, a person
  corrects them and presses a button, and the page says so.

## Test Evidence

- `src/app/dashboard/meet-the-team/*.test.tsx`, `src/lib/company-routes.test.ts`.
- Rendered with mocked answers at 1440 and 390 pixels, in the personal studio and in a made-up company.

## Blockers

None.
