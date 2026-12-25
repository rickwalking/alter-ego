# AE-0688 — Reuse saved covers on any carousel

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Created: 2026-12-23
Updated: 2026-12-23

## Goal

Every generated cover is a choice for later carousels, on Telegram and in the studio.

## Problem

A generated cover is offered only on the carousel it was made for. On 2026-12-23 there were 89 stored covers, none used on more than one carousel, and 35 of the 80 made in November and December belong to carousels that failed.

## Scope

- A cover library: the covers already stored and every new one. The owner can hide a cover.
- Creating by hand: choose a library photo, a saved cover or a new generation.
- Publish step: the cover picker also shows the saved covers.
- Telegram: the review message has a button that shows a few saved covers, least used first, and a tap puts one on slide 1.
- When a monthly limit refuses a new cover, the autopilot uses the least used saved cover instead of the default photo.
- The library belongs to one company (business profile). Covers without a profile belong to the personal one.
- After AE-0685 every asset belongs to the owner's own profile and a company may use none (`refuse_tenant_carousel`). This ticket records the company of an asset, so that a company gets its own library. The column needs a deploy one-shot, kept in `scripts/deploy/` because the script in `deploy.yml` is near its length limit.

## Non-Goals

- Sharing images between companies.
- Editing or cropping a saved cover.

## Acceptance Criteria

- [ ] WHEN a cover was generated for one carousel THE owner SHALL be able to choose it on another, when creating and at the publish step.
- [ ] WHEN the owner taps a saved cover on Telegram THE review SHALL come back with it on slide 1, and an approval of the old review SHALL be refused.
- [ ] WHEN a new cover is refused by a monthly limit THE autopilot SHALL use the least used visible cover, and the default photo when there is none.
- [ ] WHEN the owner chose a cover THE autopilot SHALL never replace it.
- [ ] WHEN a cover is hidden THE carousels that use it SHALL keep it and it SHALL not be offered again.
- [ ] WHEN a company is active THE library SHALL show, accept and pick only that company's covers; a forged id of another company SHALL be refused.
- [ ] WHEN a company has no covers THE studio and the autopilot SHALL work as today.
- [ ] Choosing a saved cover SHALL not count against the generation limits.

## Gherkin Scenarios

```gherkin
Feature: Saved covers

  Scenario: Reuse a cover on Telegram
    Given a carousel waiting for review and covers saved from other carousels
    When the owner opens the saved covers and taps one
    Then the review comes back with that cover on slide 1

  Scenario: The monthly limit is reached
    Given saved covers and no generation left this month
    When the autopilot starts a carousel
    Then slide 1 uses the least used saved cover

  Scenario: Another company
    Given a cover that belongs to the personal profile
    When a company's carousel asks for it by id
    Then it is refused
```

## Affected Areas

- Backend: cover options, creation, Telegram, autopilot
- Frontend: create form, cover picker
- Database: company, use count and visibility of a cover (a deploy one-shot if a column is added)
- API: cover library list, hide, choose on creation
- Tests: feature file, unit, browser

## Dependencies

- Blocked by: AE-0685 (how a company is chosen and separated), AE-0687
- Related: ADR-0024, ADR-0027, ADR-0032

## Implementation Plan

1. Library scoped by company, read by the picker.
2. Creation form and publish step.
3. Telegram button, then the autopilot fallback.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-23

Ticket created. The owner approved the scope, including automatic reuse at the limit.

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
