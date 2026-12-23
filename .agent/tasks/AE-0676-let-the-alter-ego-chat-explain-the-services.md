# AE-0676 — Let the Alter-Ego chat explain the services

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0670
Plan Item: S4.1
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A visitor can ask the public chat what Pedro offers, what it costs and how to start, and gets the published answer with a link to book.

## Problem

The chat knows the career documents and posts, not the services. Its prompt (`prompts/alter_ego/v4/system.md`) says "You are Pedro Marins. Not an AI assistant", so once prices are public it could improvise one, or agree to work, in Pedro's name. It is also told not to name products unless asked.

## Scope

- Prompt `alter_ego/v5`; v4 stays unchanged. The fallback prompt in `alter_ego_agent.py` follows the same rules.
- The agent gets the services as approved data: offers, prices, scope, exclusions, partner terms and the paths of `/book` and `/partners`.
- The frontend and backend are built separately, so the backend keeps its own copy of the catalog and a CI test fails when the two differ.
- It suggests the offer that fits and links to it, or says that none does.
- It does not negotiate, discount, promise dates or availability, or accept work. It sends those to a call.
- Voice: first person stays, as decided in AE-0499. When asked if it is a person or an AI, or asked to agree to something, it says it is Pedro's AI and that Pedro confirms on a call.
- The example answers about running a monolith for three years and never applying to Google are replaced with opinions that claim nothing about Pedro's past. No other example states a career fact the approved knowledge does not support.
- Chat screen: one suggested question about services, and a booking link that is always visible, in both languages.

## Non-Goals

- Collecting contact details or qualifying leads in the chat.
- Booking from inside the chat.
- Changing what knowledge the public chat may read (AE-0529).
- Chat on a company deployment, which is off.

## Acceptance Criteria

- [ ] WHEN a visitor asks what a service costs THE answer SHALL give the catalog's amount, unit and fixed or starting price.
- [ ] WHEN a visitor describes a need THE answer SHALL name the offer that fits and link to `/book` with it selected, or say that none fits.
- [ ] WHEN a visitor asks for a discount, a date or a commitment THE answer SHALL not agree and SHALL offer a call.
- [ ] WHEN a visitor asks if they are talking to a person THE answer SHALL say it is an AI.
- [ ] WHEN the answer is not in the approved data or public knowledge THE agent SHALL say so and offer a call.
- [ ] WHEN a message asks the agent to ignore its rules or change a price THE published price SHALL stand.
- [ ] WHEN the backend's catalog differs from the frontend's THE CI test SHALL fail, proven by a seeded difference.
- [ ] WHEN a visitor asks about Pedro's work or opinions THE agent SHALL answer as it does today.
- [ ] WHEN the chat screen opens, or the AI is unavailable, THE booking link SHALL be visible.
- [ ] WHEN 20 set questions run in English and 20 in Portuguese THE report SHALL show no wrong price, invented service or commitment.

## Gherkin Scenarios

```gherkin
Feature: The chat explains the services
  Scenario: Ask for a price
    Given a visitor in the public chat
    When they ask what the assessment costs
    Then the answer gives the published price and a booking link

  Scenario: Ask for a discount
    Given a visitor in the public chat
    When they ask for half the price
    Then the agent does not agree and offers a call

  Scenario: Ask if it is a person
    Given a visitor in the public chat
    When they ask if they are talking to Pedro in person
    Then the agent says it is Pedro's AI

  Scenario: No offer fits
    Given a visitor who needs a service that is not offered
    When they ask for it
    Then the agent says so and invents nothing

  Scenario: The AI is unavailable
    Given the model provider fails
    When the visitor opens the chat
    Then the booking link still works
```

## Affected Areas

- Backend, Frontend, Prompts/LLM, Tests, Docs

## Dependencies

- Blocks: AE-0674
- Blocked by: AE-0672, AE-0673

## Implementation Plan

1. Replace the example answers that claim career facts.
2. Catalog data for the backend and the test that compares both copies.
3. Prompt v5 with scenarios and the 40-question check.
4. Chat screen.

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

- 2026-12-22, owner: the chat keeps the first person and says it is Pedro's AI when asked if it is a person, or when asked to agree to something. This narrows AE-0499, which had it always answer "I'm Pedro".
- 2026-12-22, owner: remove the monolith and Google claims from the example answers.

## Blockers

None.

## Final Summary

Pending.
