# AE-0671 — Keep the homepage working without JavaScript or the backend

Status: In Development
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

- [ ] WHEN JavaScript is disabled THE homepage SHALL show every section.
- [ ] WHEN the backend refuses connections or never replies THE homepage SHALL render within 3 seconds.
- [ ] WHEN the feed is empty or unavailable THE latest posts section SHALL be left out.
- [ ] WHEN reduced motion is on THE sections SHALL appear without animation.
- [ ] WHEN the feed is available THE homepage SHALL show the same posts as today.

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

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.
Development started on `feat/ae-0671-resilient-homepage` (own worktree, based on `b56ccd14`).

## Files Touched

Pending.

## Test Evidence

Pending.

## QA Report

Pending.

## Decision Log

Pending.

## Blockers

None.

## Final Summary

Pending.
