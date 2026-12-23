# AE-0670 — Launch the Marins Solutions commercial site

Status: Intake
Tier: T2
Priority: High
Type: Epic
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: none
Plan Item: Sprint 1
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A referred CTO finds an offer, its scope and a way to book without using the chat. An agency owner gets a partner page to share. Both work when the AI backend is down.

## Problem

The homepage presents a chatbot and a blog. It names no service, price or way to book a call.

## Scope

- Children, in order:
  1. AE-0671: Keep the homepage working without JavaScript or the backend
  2. AE-0672: Add the service catalog, booking page and privacy pages
  3. AE-0673: Add the agency partners page
  4. AE-0676: Let the Alter-Ego chat explain the services
  5. AE-0683: Put the approved texts on the homepage, `/partners` and `/book`
  6. AE-0674: Rewrite the homepage, menu and footer (the launch)
  7. AE-0675: Titles, link previews, sitemap and launch checks
- No child may link to a page that is not live, because every merge to `main` deploys production.
- No ADR: the scheduler is a link, URLs stay shared between languages and the site stores nothing new.

## Non-Goals

- Labs, Insights and case study pages.
- Analytics, CRM or n8n.
- Lead capture or booking inside the chat.
- Separate URLs per language.

## Acceptance Criteria

- [ ] WHEN a visitor opens the homepage THE offer, its price and a booking link SHALL be reachable without chat or sign-in.
- [ ] WHEN the backend is down THE homepage, `/partners` and `/book` SHALL stay usable.
- [ ] WHEN an existing public URL is opened THE page SHALL work as before.
- [ ] WHEN a company deployment runs THE new pages and files SHALL not be served.
- [ ] WHEN AE-0674 is merged THE owner SHALL have approved the copy, both privacy texts and the booking link.

## Gherkin Scenarios

```gherkin
Feature: Commercial site
  Scenario: A CTO books an assessment
    Given a visitor on the homepage
    When they choose the assessment
    Then the booking page has it selected and links to the scheduler with it

  Scenario: An agency owner shares the partner page
    Given an agency owner with the partner page link
    When their colleague opens it and asks for a call
    Then the booking page has the partnership selected

  Scenario: The AI backend is down
    Given the backend does not answer
    When a visitor opens the homepage
    Then the offers and booking links are shown
```

## Affected Areas

- Frontend, Tests, Docs

## Dependencies

- Blocks: all children
- Blocked by: none

## Implementation Plan

1. Run the children in order, one branch and PR each.
2. Launch with AE-0674.
3. Run the launch checks in AE-0675.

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
