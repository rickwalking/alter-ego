# AE-0656 — Create the seguros de vida persona, rubric and sources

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

The insurance profile has a real voice, rubric and source set that a specialist has read.

## Problem

A profile with generic settings produces generic decks. The draft YAML was written from public sources and nobody in the business has reviewed it.

## Scope

- Idempotent seed for the persona and the rubric, linked by the profile.
- Stored text of Lei 15.040/2024 with article anchors, plus selected Susep consumer pages, each with its access date.
- 8 starting topics, each with its articles and the question it answers.
- At least 3 writing samples.
- An approval step for the insurance company: a named, qualified person there reads and approves the persona, the samples, the topics and the reference deck wording.
- The mark as an SVG asset.

## Non-Goals

- A real broker name, logo or Susep registration, until supplied.
- Any change to the existing "Pedro" persona row.

## Acceptance Criteria

- [ ] WHEN the seed runs twice THE second run SHALL change nothing, and the "Pedro" persona row SHALL be identical before and after.
- [ ] WHEN a topic is listed THE entry SHALL name at least one stored source passage.
- [ ] WHEN the insurance company approves the material THE approval SHALL be recorded here by role and date, with the version approved. Without it the ticket is not done.
- [ ] WHEN approved text changes THE approval SHALL be asked for again.

## Gherkin Scenarios

```gherkin
Feature: Life insurance profile data
  Scenario: Seed twice
    Given the persona and rubric were already seeded
    When the seed runs again
    Then nothing changes

  Scenario: The personal persona is safe
    Given the persona named Pedro exists
    When the insurance seed runs
    Then the Pedro persona is unchanged

  Scenario: Topic without a source
    Given a starting topic with no stored passage
    When the seed validates
    Then it fails and names the topic
```

## Affected Areas

- Backend, Database, Tests, Docs

## Dependencies

- Blocks: AE-0659
- Blocked by: AE-0647, AE-0655
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Source pack.
2. Seed script.
3. Approval by the insurance company.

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
