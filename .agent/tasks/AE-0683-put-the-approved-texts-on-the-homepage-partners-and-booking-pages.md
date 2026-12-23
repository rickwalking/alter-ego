# AE-0683 — Put the approved texts on the homepage, partners and booking pages

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0683-approved-site-copy
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.3
Created: 2026-12-23
Updated: 2026-12-23

## Goal

The homepage says what Pedro offers, and an agency owner can find `/partners` from it.

## Problem

The homepage opens with the chatbot. Nothing links to `/partners`, and that page repeats some of its terms in its steps.

## Scope

- Homepage: a new headline and subtitle, a button to `/book` and one to `/chat`, and a card that links to `/partners`.
- The card grid lines up with four cards at every width.
- `/partners`: four steps and four terms. The steps state the mutual NDA, the small first step and a rate for each project.
- `/book`: new service summaries. The prices do not change.

## Non-Goals

- The new homepage, menu and footer (AE-0674).
- The texts the chat uses (AE-0676).

## Acceptance Criteria

- [x] WHEN the homepage opens THE headline, subtitle, buttons and agency card SHALL show the approved texts in both languages.
- [x] WHEN a visitor follows the agency card THE partner page SHALL open.
- [x] WHEN the homepage is 375 to 1440 px wide THE cards SHALL line up with no horizontal scrolling.
- [x] WHEN `/partners` opens THE page SHALL state every term it stated before.
- [x] WHEN `/book` opens THE services SHALL show the approved summaries with the same prices.
- [x] WHEN a company deployment runs THE homepage and its new links SHALL not be served.

## Gherkin Scenarios

See `frontend/tests/features/approved-site-copy-ae0683.feature`.

```gherkin
Feature: Homepage that opens with what I do
  Scenario: An agency finds its page
    When a visitor follows the card for agencies
    Then the partner page opens
```

## Affected Areas

- Frontend, Tests

## Dependencies

- Blocks: AE-0674
- Blocked by: AE-0673

## Implementation Plan

1. Scenarios and tests.
2. Texts, buttons, card and grid.
3. Screenshots for the owner.

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-23

Started on `feat/ae-0683-approved-site-copy`. Scenarios and failing tests first, then the texts, the card and the grid.
Full frontend gates green. External QA: FAIL, fixed, then WARN with no blockers; its test gaps are fixed.

## Files Touched

- `frontend/src/app/(public)/(marketing)/` (hero, features, partners page)
- `frontend/src/i18n/locales/en.json`, `pt.json`
- `frontend/tests/features/`, `frontend/tests/e2e/`, both Playwright configs

## Test Evidence

See `.agent/reports/AE-0683.dev-summary.md`.

## QA Report

- `.agent/reports/AE-0683.qa.md` (mode: external, WARN with no blockers after one fix round).

## Decision Log

- The agency card is the last of three equal cards under the chat card, in one row above 900 px and in one column below.
- The homepage shows no badge today, so its approved text is stored but not visible.
- The texts that only the old hero used are removed from both languages.

## Blockers

None.

## Final Summary

The approved texts on the three pages, and a homepage card for agencies. The owner still has to see the screenshots.
