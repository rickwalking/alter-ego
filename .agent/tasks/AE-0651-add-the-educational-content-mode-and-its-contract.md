# AE-0651 — Add the educational content mode and its contract

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-04
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A carousel can explain a rule without pretending there is news.

## Problem

Every current mode needs a recent event or a personal thesis. Forcing an evergreen topic into `news_analysis` would make the model invent an event.

## Scope

- `educational` content mode and an `educational_v1.yaml` contract. Roles on existing slide types, as in ADR-0021: hook, `overview` (summary), 3 or 4 `rule` (content), twist, save, CTA. 7 or 8 slides, default 8.
- Every `rule` and twist slide carries a citation (source id and short label).
- The mode is enabled by the profile, and only `seguros-de-vida` enables it.

## Non-Goals

- New slide types.
- Changes to `hero_lower_third_v1` to `v4` or `pov_hook_v1`.

## Acceptance Criteria

- [ ] WHEN an educational outline is built THE role order SHALL follow the contract, with no `news` role.
- [ ] WHEN a rule slide has no citation THE contract gate SHALL block the deck.
- [ ] WHEN PT and EN are generated THE roles, item counts and citations SHALL match.
- [ ] WHEN an existing contract is loaded THE checksum SHALL equal the baseline.

## Gherkin Scenarios

```gherkin
Feature: Educational carousels
  Scenario: Explain a rule
    Given a sourced topic about life insurance beneficiaries
    When an educational carousel is generated
    Then it has the overview role and no news role
    And every rule slide has a citation

  Scenario: Rule without a source
    Given a draft whose third slide has no citation
    When the contract gate runs
    Then the deck is blocked and the slide is named

  Scenario: Locale parity
    Given an educational deck in Portuguese
    When it is translated to English
    Then roles, item counts and citations are the same
```

## Affected Areas

- Backend, Frontend, Tests

## Dependencies

- Blocks: AE-0652, AE-0653
- Blocked by: AE-0648
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Contract and loader tests.
2. Mode constants, policy and role layouts.
3. Frontend enum and labels.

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
