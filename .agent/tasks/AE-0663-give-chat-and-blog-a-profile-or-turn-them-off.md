# AE-0663 — Give chat and blog a profile, or turn them off

Status: Intake
Tier: T2
Priority: Low
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: After the beta
Plan Item: GEN-10
Created: 2026-12-22
Updated: 2026-12-22

## Goal

Chat and blog never speak as Pedro for another business.

## Problem

`alter_ego_agent.py:73` and the `alter_ego` and `blog` prompts state one person's identity.

## Scope

- A capability flag per profile, off by default.
- An institutional chat that says it is an assistant, with its own public knowledge scope.

## Non-Goals

- Changing Pedro's chat or blog.

## Acceptance Criteria

- [ ] WHEN a capability is off THE routes and menu items SHALL be unavailable for that profile.
- [ ] WHEN the institutional chat answers THE SYSTEM SHALL not claim to be a person.
- [ ] WHEN it searches THE results SHALL come only from its own public scope.

## Gherkin Scenarios

```gherkin
Feature: Chat and blog per profile
  Scenario: Capability off
    Given a profile with chat turned off
    When a visitor opens chat for it
    Then it is unavailable

  Scenario: Knowledge scope
    Given a document that belongs only to pedro
    When the institutional chat is asked about it
    Then nothing from it is returned
```

## Affected Areas

- Backend, Frontend, Prompts/LLM, Tests

## Dependencies

- Blocks: none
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
