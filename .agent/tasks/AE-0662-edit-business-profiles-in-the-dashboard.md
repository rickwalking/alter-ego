# AE-0662 — Edit business profiles in the dashboard

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: After the beta
Plan Item: GEN-09
Created: 2026-12-22
Updated: 2026-12-22

## Goal

An administrator changes a profile without a pull request.

## Problem

In the beta a profile is a file in the repository.

## Scope

- Immutable revisions in the database behind the same repository port.
- Draft, validate, preview, compare and activate.

## Non-Goals

- Editing prompts or templates.

## Acceptance Criteria

- [ ] WHEN two administrators activate at once THE second SHALL get 409.
- [ ] WHEN a draft is invalid THE active revision SHALL stay unchanged.
- [ ] WHEN a non-admin calls these routes THE API SHALL return 403.
- [ ] WHEN a new revision is active THE carousels in progress SHALL keep their snapshot.

## Gherkin Scenarios

```gherkin
Feature: Profile editing
  Scenario: Activate a valid draft
    Given a valid draft
    When an administrator activates it
    Then new carousels use it and existing ones do not change

  Scenario: Concurrent activation
    Given two administrators on the same revision
    When both activate
    Then the second gets a conflict
```

## Affected Areas

- Backend, Frontend, Database, API, Tests

## Dependencies

- Blocks: AE-0665
- Blocked by: AE-0659
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Plan after the beta.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Personal profile goldens pass
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the generalization plan, narrowed for the presentation beta.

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
