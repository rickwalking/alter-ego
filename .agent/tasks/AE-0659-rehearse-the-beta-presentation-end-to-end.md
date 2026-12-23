# AE-0659 — Rehearse the beta presentation end to end

Status: In Development
Tier: T2
Priority: High
Type: Task
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0659-beta-rehearsal
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-12
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The presentation runs twice in a row without help from a developer.

## Problem

The reference deck was hand-built. Until the real pipeline produces decks of that quality, there is nothing honest to show.

## Scope

- Playwright flow on the insurance deployment: enter a topic, approve each phase, export PT and EN.
- Five real insurance decks and two personal decks through the real pipeline. Insurance decks run on the insurance deployment; personal decks run on a non-production personal one.
- Move `seguros-de-vida` from `draft` to `beta` once every part it references exists and AE-0658 is merged.
- A one-page presenter script with a pre-generated deck as fallback.
- Results: time, cost, blocks, repairs and the owner's verdict per deck.

## Non-Goals

- Production publication.
- The 90-run evaluation (see AE-0665).

## Acceptance Criteria

- [ ] WHEN the flow runs twice on a clean environment THE exports SHALL be produced both times with no manual fix.
- [ ] WHEN the five insurance decks are reviewed THE owner SHALL accept at least four on design without changes.
- [ ] WHEN a deck is shown in the presentation THE insurance company SHALL have approved its wording, recorded by role and date. Rejected decks are listed with the reason.
- [ ] WHEN all exports are scanned THE identity denylist and slop gate SHALL report zero.
- [ ] WHEN the two personal decks are compared with the baseline THE owner SHALL see no difference in style.

## Gherkin Scenarios

```gherkin
Feature: Beta rehearsal
  Scenario: Insurance deck from topic to export
    Given a presenter on the seguros-de-vida profile
    When they enter a topic and approve every phase
    Then PT and EN decks are exported and nothing is published

  Scenario: The model provider is down
    Given the provider fails during the rehearsal
    When the presenter opens the fallback deck
    Then a finished deck generated earlier is shown

  Scenario: Personal deck on its own deployment
    Given the personal deployment on the same release
    When the presenter generates a deck
    Then it uses the current style and voice
```

## Affected Areas

- Backend, Frontend, Tests, Docs

## Dependencies

- Blocks: AE-0660, AE-0661, AE-0662, AE-0663
- Blocked by: AE-0654, AE-0655, AE-0656, AE-0657, AE-0658, AE-0664
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Set up the environment.
2. Automate the flow.
3. Run, review and record.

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
