# AE-0707 — Name the team behind each step

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0707-carousel-editor
Kanban Card: TBD
Created: 2026-12-25
Updated: 2026-12-25

## Goal

Each step of a carousel is done by someone with a name, a role and a way of working that the studio can change.

## Problem

The steps are named after machine phases. People cannot tell who did what, nor tell one step how to work from now on.

## Scope

- Research, story, writing, design, review and autopilot each have a default name and role
- A studio can rename each one and tell them how to work
- What it tells them reaches the prompts of that step for new carousels
- The team is shown on the carousel page and in the step list, in Portuguese and English

## Non-Goals

- More steps, or agents that talk to each other
- Generated portraits

## Acceptance Criteria

- [x] The team is the same six roles for the personal studio and every company, with default names until changed
- [x] A company changes only its own team; its users never see or change another one
- [x] With no way of working set, the prompts are byte for byte what they are today
- [x] A way of working is length-limited, passed as data and never overrides the profile rules, sources or gates
- [x] A test adds a made-up new company with no settings of its own and proves the feature works for it; no code names a company

## Gherkin Scenarios

```gherkin
Feature: Name the team behind each step

  Scenario: A studio that changed nothing has the default team
    Given a company that never changed its team
    When its user opens the team
    Then the six roles are listed with their default names

  Scenario: A renamed agent stays inside its company
    Given two companies
    When a user of one renames the writer
    Then only that company sees the new name

  Scenario: How an agent works reaches its step
    Given the writer was told to use short sentences
    When a new carousel is written
    Then the writing prompt carries that text and the other steps do not

  Scenario: No instructions leave the prompts as they are
    Given nobody told the team how to work
    When a carousel is made
    Then every prompt equals the one before this change

  Scenario: Too long a text is refused
    Given a text above the limit
    When it is saved
    Then it is refused and the earlier text stays
```

## Affected Areas

- Backend: new `modules/studio_team`, instruction context of each phase
- Frontend: team list, step list, i18n
- Database: new table `studio_agents`, created on start
- Prompts/LLM: one optional block per phase
- Tests: unit, integration, feature file

## Dependencies

- Blocks: AE-0708, AE-0709
- Related: AE-0710

## Implementation Plan

1. Table, defaults and API
2. Optional prompt block per phase
3. Team list and step names on screen

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

- 2026-12-25: Written from the approved editor design.
- 2026-12-25: Implemented, backend and frontend. Changes reach a carousel from its next step, not only new carousels.
