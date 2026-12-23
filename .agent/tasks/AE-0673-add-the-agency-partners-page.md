# AE-0673 — Add the agency partners page

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0673-agency-partners-page
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.4
Created: 2026-12-22
Updated: 2026-12-23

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

- [x] WHEN `/partners` opens THE page SHALL show the engagement steps and every term in both languages.
- [x] WHEN a visitor asks for a partnership call THE booking page SHALL open with the partnership selected.
- [x] WHEN `/partners?lang=en` opens THE page SHALL be in English whatever the cookie or browser says.
- [x] WHEN the backend is down or JavaScript is disabled THE page SHALL work.
- [x] WHEN a company deployment runs THE page SHALL not be served.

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

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.

### 2026-12-23

Started on `feat/ae-0673-agency-partners-page`. Scenarios and failing tests first, then the page in both languages.
Full frontend gates green. External QA: FAIL, fixed, then WARN with no blockers.

## Files Touched

- `frontend/src/app/(public)/(marketing)/partners/`
- `frontend/src/i18n/locales/en.json`, `pt.json`, `frontend/src/i18n/company-messages.ts`
- `frontend/src/constants/service-catalog.ts`, `public-routes.ts`, `frontend/src/modules/identity/guards.ts`, `frontend/src/lib/page-metadata.ts`
- `frontend/scripts/url-inventory.snapshot.json`, `frontend/playwright.config.ts`, `frontend/playwright.resilience.config.ts`
- `frontend/tests/features/partners-page-ae0673.feature`, `frontend/tests/e2e/partners.spec.ts`

## Test Evidence

See `.agent/reports/AE-0673.dev-summary.md`.

## QA Report

- `.agent/reports/AE-0673.qa.md` (mode: external, WARN with one accepted finding after one fix round).

## Decision Log

- The sample is a short assessment of the tool that writes this site's carousels and posts. It carries the date it was checked against the code.
- The page names no price, not even the assessment's, because agency rates are agreed per project.
- The steps and terms are written once per language in the `partners` messages, which a company deployment does not receive.

## Blockers

None.

## Final Summary

`/partners` in both languages, with a sample assessment of the site's own writing tool. The texts wait for the owner.
