# AE-0671 — Keep the homepage working without JavaScript or the backend

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Claude (developer)
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0671-resilient-homepage
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.1, S1.3
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The homepage shows its content without JavaScript, and quickly when the backend does not answer.

## Problem

`components/scroll-reveal.tsx` renders its children with `opacity: 0` until JavaScript runs, so everything below the hero is invisible without it. `loadLandingFeeds` waits for two backend calls with no timeout, so a backend that hangs also hangs the page. An empty feed shows a "no posts" box.

## Scope

- `ScrollReveal` is visible in the server HTML and animates only when JavaScript runs and motion is allowed.
- A time limit on the homepage feeds.
- The latest posts section is left out when it has no posts.
- Baseline screenshots at 375, 768 and 1440 px, attached to the PR.

## Non-Goals

- New copy or sections.
- Changing the feeds of `/blog` or `/carousels`.

## Acceptance Criteria

- [x] WHEN JavaScript is disabled THE homepage SHALL show every section.
- [x] WHEN the backend refuses connections or never replies THE homepage SHALL render within 3 seconds.
- [x] WHEN the feed is empty or unavailable THE latest posts section SHALL be left out.
- [x] WHEN reduced motion is on THE sections SHALL appear without animation.
- [x] WHEN the feed is available THE homepage SHALL show the same posts as today.

## Gherkin Scenarios

```gherkin
Feature: Resilient homepage
  Scenario: JavaScript is disabled
    Given a browser without JavaScript
    When the homepage opens
    Then every section is visible

  Scenario: The backend never replies
    Given a backend that accepts connections and never replies
    When the homepage opens
    Then it renders within 3 seconds without the posts section

  Scenario: The feed has posts
    Given published posts
    When the homepage opens
    Then the latest posts are shown
```

## Affected Areas

- Frontend, Tests

## Dependencies

- Blocks: AE-0674
- Blocked by: none

## Implementation Plan

1. Scenarios and failing tests.
2. `ScrollReveal`, feed time limit, empty section.
3. Playwright with JavaScript off and with a backend that hangs.

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.
Development started on `feat/ae-0671-resilient-homepage` (own worktree, based on `b56ccd14`).
Implemented, gates green, PR #401 opened. External QA: WARN, fixed, then PASS.
PR #401 merged as `c762d9b7`, but its deploy failed: `playwright.resilience.config.ts` imports from `tests/`, which `.dockerignore` leaves out, so `next build` failed its type check in the image. Production stayed on the previous version. Fixed on `fix/ae-0671-docker-build-context` by leaving the Playwright configs out of the image, with `docker-build-context.test.ts` as the regression test. No user-visible behavior change, so no new `.feature`.

## Files Touched

- `frontend/src/components/scroll-reveal.tsx` (+ new test)
- `frontend/src/lib/server-fetch.ts`, `frontend/src/constants/server-fetch.ts` (opt-in time limit)
- `frontend/src/app/(public)/(marketing)/marketing-latest-posts-data.ts` (+ new test), `marketing-latest-posts.tsx` (+ test)
- `frontend/tests/features/resilient-homepage-ae0671.feature`, `landing-latest-posts-published-only-ae0449.feature`
- `frontend/tests/e2e/home-resilience.spec.ts`, `helpers/fake-backend.ts`, `frontend/playwright.resilience.config.ts`,
  `frontend/playwright.config.ts`, `frontend/package.json` (`test:e2e:resilience`)

## Test Evidence

- Hang reproduced on the unmodified code: the feed loader was still pending after 3 s against a local server that never
  replies, the browser timed out at 3 s, and `curl` got no byte in 30 s.
- After the change: `npm run test:e2e:resilience` 7/7 against a production build; the page loads in about 2.2 s with a
  backend that never replies.
- New and changed unit tests pass; gates in `.agent/reports/AE-0671.dev-summary.md`. Mutation: CI only (AE-0448).

## QA Report

- `.agent/reports/AE-0671.qa.md` (mode: external, PASS after one fix round).

## Decision Log

- Time limit of 2 s per feed, in parallel, to stay inside the 3 s in the acceptance criteria. It is opt-in per call, so
  `/blog`, `/carousels` and the sitemap send the same requests as before.
- A section already on screen when JavaScript starts is not animated: hiding it after it was painted would make it blink.
- The AE-0449 scenarios that expected a "no posts" box now expect the section to be left out.
- The stats block still shows 0 carousels when the carousel feed is unavailable. Existing behaviour, not in this ticket.

## Blockers

None.

## Final Summary

The homepage is readable without JavaScript and loads in about 2.2 s when the backend hangs. PR #401.
