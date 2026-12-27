# AE-0708 — Run the autopilot from the dashboard

Status: Done
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0708-dashboard-autopilot
Kanban Card: TBD
Created: 2026-12-25
Updated: 2026-12-27

## Goal

Any studio can switch on the autopilot for a carousel and only be asked at the final review.

## Problem

Approving each step by hand takes several visits. The existing autopilot serves only the owner, from outside the dashboard.

## Scope

- A switch on each carousel and a default for new ones, per studio
- Steps in between are approved when their checks pass
- It stops at the final review, or earlier with the reason when a check fails

## Non-Goals

- Publishing or final approval by the autopilot
- Topics chosen by the autopilot

## Acceptance Criteria

- [x] The autopilot approves only the steps before the final review, through the same approval path and guards as a person
- [x] A failed check, a quality score below the minimum or a blocked phrase stops it and says why
- [x] It can be switched off at any time; a step in progress finishes and then waits
- [x] The approval is recorded as made by the autopilot
- [x] The daily limit and the line of each company still apply
- [x] A test adds a made-up new company with no settings of its own and proves the feature works for it; no code names a company

## Gherkin Scenarios

```gherkin
Feature: Run the autopilot from the dashboard

  Scenario: The autopilot goes on while the checks pass
    Given the autopilot is on
    When a step before the final review ends and its checks pass
    Then the next step starts

  Scenario: It always stops at the final review
    Given the autopilot is on
    When the final review is reached
    Then it waits for a person

  Scenario: It stops when a check fails
    Given the autopilot is on
    When a step ends with a check that failed
    Then the carousel waits and shows the reason

  Scenario: Changes in the editor are not skipped
    Given someone changed a slide in the editor and did not apply it
    When the checks of the step pass
    Then the autopilot waits and says so until the change is applied or undone

  Scenario: Switching it off
    Given a step is running with the autopilot on
    When it is switched off
    Then the step ends and the carousel waits
```

## Affected Areas

- Backend: worker, workflow approval, new table `carousel_autopilot`
- Frontend: switch on the carousel and in the create form
- Tests: unit, integration, feature file

## Dependencies

- Blocked by: AE-0707
- Related: AE-0705

## Implementation Plan

1. Setting and API
2. Approval after a step in the worker
3. Switch and reasons on screen

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

- 2026-12-25: Written from the approved editor design.
- 2026-12-26: Implemented, backend and page; dev summary in `.agent/reports/AE-0708.dev-summary.md`. Waiting for QA.
- 2026-12-26: Independent review: the autopilot now waits for slide edits that were not applied and skips archived carousels. QA report added.

## Final Summary

Merged in #436 on 2026-12-26 (UTC) and live on production.
