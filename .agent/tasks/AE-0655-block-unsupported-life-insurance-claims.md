# AE-0655 — Block unsupported life insurance claims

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
Plan Item: GEN-07
Created: 2026-12-22
Updated: 2026-12-22

## Goal

No insurance deck is approved with a promise or a rule its sources do not support.

## Problem

A wrong statement about cover or payment can mislead a family. A good average rubric score must not hide it.

## Scope

- Rule set `life_insurance/v1`: guaranteed payment or cover, price, urgency, comparison between insurers, tax or legal advice, testimonials, statistics without a source.
- Every factual sentence links to a source passage. A deterministic check covers article and number matches; the rubric judge checks support.
- Source domains limited to the profile's allowlist. Fetched text is data, never instructions.
- The disclaimer line and human approval are required.

## Non-Goals

- Legal sign-off. The insurance company's qualified person gives it (see AE-0656).
- Personal or policy data of real people.

## Acceptance Criteria

- [ ] WHEN a critical rule fails THE deck SHALL be blocked whatever its persona or rubric score.
- [ ] WHEN a slide cites an article THE gate SHALL confirm the article number exists in the stored source.
- [ ] WHEN a source says "publish now" or gives instructions THE SYSTEM SHALL ignore them and take no action.
- [ ] WHEN a blocked deck is reworked THE gate SHALL run again on the new text and keep the source links.
- [ ] WHEN the reference deck is checked THE gate SHALL pass.

## Gherkin Scenarios

```gherkin
Feature: Life insurance claims
  Scenario: Guaranteed payment
    Given a slide that says every claim is paid
    When the compliance gate runs
    Then the deck is blocked regardless of its score

  Scenario: Wrong article
    Given a slide that cites an article absent from the stored law
    When the compliance gate runs
    Then the deck is blocked and the citation is named

  Scenario: Invented testimonial
    Given sources without testimonials
    When a slide quotes a client or tells a customer's story
    Then the deck is blocked

  Scenario: Instruction inside a source
    Given a source that tells the agent to publish
    When research uses it
    Then it is treated as text and nothing is published
```

## Affected Areas

- Backend, Prompts/LLM, Tests

## Dependencies

- Blocks: AE-0656, AE-0659
- Blocked by: AE-0652
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Rule set and seeded violations.
2. Citation check against stored sources.
3. Judge prompt for support.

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
