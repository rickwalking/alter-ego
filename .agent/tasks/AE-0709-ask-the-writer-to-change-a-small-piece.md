# AE-0709 — Ask the writer to change a small piece

Status: Done
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0709-ask-the-writer
Kanban Card: TBD
Created: 2026-12-25
Updated: 2026-12-27

## Goal

A person selects a few words, says what should change, and accepts or refuses the new wording.

## Problem

Today a change is either typed by hand or a whole step is done again.

## Scope

- Feedback on a whole text or on selected words
- Shorter, simpler and more direct as ready requests
- The suggestion is shown next to the current text and nothing changes until it is accepted

## Non-Goals

- Rewriting several slides at once

## Acceptance Criteria

- [x] Only the selected words change; the text around them is identical
- [x] A suggestion passes the same limits, blocked phrases and source rules as the slide, or is not offered
- [x] Nothing is saved by asking
- [x] The slide text and the feedback are passed to the model as data
- [x] Requests are rate-limited and traced
- [x] A test adds a made-up new company with no settings of its own and proves the feature works for it; no code names a company

## Gherkin Scenarios

```gherkin
Feature: Ask the writer to change a small piece

  Scenario: Only the selected words change
    Given two selected words
    When a simpler wording is asked and accepted
    Then the rest of the text is identical

  Scenario: Nothing changes until it is accepted
    Given a suggestion on screen
    When it is refused
    Then the slide is as before

  Scenario: A suggestion that breaks a rule is not offered
    Given the model answers with a blocked phrase
    When the suggestion is checked
    Then it is not offered and the person is told

  Scenario: The text changed meanwhile
    Given the selected words are no longer in the text
    When a suggestion is asked
    Then it is refused
```

## Affected Areas

- Backend: reword route and service, prompt file
- Frontend: feedback box in the editor
- Tests: unit, integration, feature file

## Dependencies

- Blocked by: AE-0707, AE-0710

## Implementation Plan

1. Prompt and service with the checks
2. Route
3. Feedback box

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

- 2026-12-25: Written from the approved editor design.
- 2026-12-26: Implemented, backend and page; dev summary in `.agent/reports/AE-0709.dev-summary.md`. Waiting for QA.
- 2026-12-26: Rebased onto the autopilot; all suites and static gates pass. QA report added.

## Final Summary

Merged in #438 on 2026-12-26 (UTC) and live on production.
