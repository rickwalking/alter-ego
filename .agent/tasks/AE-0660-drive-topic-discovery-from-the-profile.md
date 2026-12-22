# AE-0660 — Drive topic discovery from the profile

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: After the beta
Plan Item: GEN-06
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The Scout proposes topics that fit each profile.

## Problem

`ops/grokbot/grok-bot/v3/routine.md` hard-codes AI searches, a developer audience and the weekly mix.

## Scope

- Queries, sources, relevance, cadence and allowed modes per profile, in a new routine version.
- Topics carry a profile key, and intake rejects a topic that does not fit it.

## Non-Goals

- Giving the Scout permission to publish.
- Changing routine v3.

## Acceptance Criteria

- [ ] WHEN a topic lacks an accepted source or fits another sector THE intake SHALL reject it with a reason.
- [ ] WHEN the same topic is sent twice THE SYSTEM SHALL store it once.
- [ ] WHEN routine v3 posts a topic without a key THE SYSTEM SHALL treat it as `pedro`.

## Gherkin Scenarios

```gherkin
Feature: Discovery per profile
  Scenario: Insurance topic
    Given a sourced insurance topic with the seguros-de-vida key
    When the Scout posts it
    Then it is stored for that profile

  Scenario: Wrong sector
    Given an AI model launch sent with the seguros-de-vida key
    When intake checks it
    Then it is rejected with a reason
```

## Affected Areas

- Backend, Prompts/LLM, Tests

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
