# AE-0665 — Evaluate quality and run the assisted pilot

Status: Intake
Tier: T3
Priority: Medium
Type: Task
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: After the beta
Plan Item: GEN-12
Created: 2026-12-22
Updated: 2026-12-22

## Goal

Evidence shows the product is safe to give to a real client.

## Problem

The beta proves the idea on a handful of decks.

## Scope

- Three profiles, 10 briefs each, 3 runs each, plus an adversarial set. Budget approved first.
- Assisted pilot with a test account, then the client's own.

## Non-Goals

- Lowering a threshold to pass.

## Acceptance Criteria

- [ ] WHEN the evaluation ends THE report SHALL give results per profile and format, with cost and p50/p95 latency.
- [ ] WHEN any deck leaks another profile's identity or contains an unsupported critical claim THE pilot SHALL not start.
- [ ] WHEN the pilot publishes THE post SHALL have a recorded human approval.

## Gherkin Scenarios

```gherkin
Feature: Pilot evaluation
  Scenario: Evaluation passes
    Given frozen models, prompts and sources
    When all runs finish
    Then the report shows results per profile and format

  Scenario: Identity leak
    Given one deck that shows another profile's name
    When the report is reviewed
    Then the pilot does not start
```

## Affected Areas

- Backend, Tests, Docs

## Dependencies

- Blocks: none
- Blocked by: AE-0660, AE-0661, AE-0662, AE-0664
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Agree thresholds and budget.
2. Run and report.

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
