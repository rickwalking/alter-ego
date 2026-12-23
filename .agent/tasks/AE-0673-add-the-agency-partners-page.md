# AE-0673 — Add the agency partners page

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.4
Created: 2026-12-22
Updated: 2026-12-22

## Goal

An agency owner can send one page to a delivery lead that answers their first questions.

## Problem

Agencies have no page that explains how a partnership works.

## Scope

- `/partners`, in both languages, with a call to action to `/book?service=partner`.
- The first engagement, step by step.
- Terms: white-label work; joining client meetings as part of the agency's team; a mutual NDA; project work passes on full payment while general tools and earlier code stay with Pedro; working hours from Rio, one or two hours ahead of US Eastern; an assessment as a small first step; agency rates agreed per project.
- One sample deliverable made from Pedro's own product, not client work.
- The page is not linked from the menu yet.

## Non-Goals

- Publishing agency prices.
- Promising response times or fixed hours.

## Acceptance Criteria

- [ ] WHEN `/partners` opens THE page SHALL show the engagement steps and every term in both languages.
- [ ] WHEN a visitor asks for a partnership call THE booking page SHALL open with the partnership selected.
- [ ] WHEN `/partners?lang=en` opens THE page SHALL be in English whatever the cookie or browser says.
- [ ] WHEN the backend is down or JavaScript is disabled THE page SHALL work.
- [ ] WHEN a company deployment runs THE page SHALL not be served.

## Gherkin Scenarios

```gherkin
Feature: Partner page
  Scenario: Ask for a partnership call
    Given an agency owner on the partner page
    When they ask for a call
    Then the booking page has the partnership selected

  Scenario: Shared link in English
    Given a browser set to Portuguese
    When it opens the partner page with lang=en
    Then the page is in English

  Scenario: The backend is down
    Given the backend does not answer
    When the partner page opens
    Then all its content is shown
```

## Affected Areas

- Frontend, Tests

## Dependencies

- Blocks: AE-0674
- Blocked by: AE-0672

## Implementation Plan

1. Scenarios and copy.
2. Page and sample deliverable.
3. Playwright in both languages.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.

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
