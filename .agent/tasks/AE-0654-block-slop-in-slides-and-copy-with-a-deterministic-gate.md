# AE-0654 — Block slop in slides and copy with a deterministic gate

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

A deck with a known slop pattern cannot reach human review.

## Problem

The current gates catch broken copy, not generic work. The owner's reference lists 18 visual patterns, and generic phrases pass every existing check.

## Scope

- Visual rules from the table in `docs/design/business-profiles/README.md`, measured on computed styles in the export browser: gradients, shadows, blur, glow, side borders, radius, off-palette colors, bordered text containers, fonts, heading ratio, repeated compositions.
- Copy rules: profile clichés, "não é só X, é Y" constructions in PT and EN, headings that share no word with the topic or sources.
- Each violation names the slide, the rule and a fix, and feeds the existing repair loop with a bounded number of attempts.
- Rules run when the profile's slop gate is `blocking`. For `pedro` it is off.

## Non-Goals

- An LLM taste score.
- Applying the rules to Neon Shell.

## Acceptance Criteria

- [ ] WHEN each rule is given a seeded violation THE gate SHALL fail with that rule's code; one test per rule.
- [ ] WHEN the reference deck is checked THE gate SHALL pass with no violations.
- [ ] WHEN repairs run out THE deck SHALL stop at review as blocked, never as approved.
- [ ] WHEN a `pedro` deck is generated THE gate SHALL not run and its behavior SHALL equal the baseline.

## Gherkin Scenarios

```gherkin
Feature: Slop gate
  Scenario: Gradient button
    Given a slide with a gradient-filled button
    When the slop gate runs
    Then the deck is blocked with the gradient rule and the slide number

  Scenario: Sector cliché
    Given a heading that says "Proteja quem você ama"
    When the slop gate runs
    Then the deck is blocked and the phrase is quoted

  Scenario: The personal profile is exempt
    Given a pedro deck in Neon Shell
    When its gates run
    Then the slop gate is not evaluated
```

## Affected Areas

- Backend, Tests, Docs

## Dependencies

- Blocks: AE-0659
- Blocked by: AE-0653, AE-0652
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Rule registry with codes and fix text.
2. Computed-style probe in the export step.
3. Copy rules and repair feedback.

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
