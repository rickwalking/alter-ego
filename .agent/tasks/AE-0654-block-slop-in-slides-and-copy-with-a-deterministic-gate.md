# AE-0654 — Block slop in slides and copy with a deterministic gate

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0654-slop-gate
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

- [x] WHEN each rule is given a seeded violation THE gate SHALL fail with that rule's code; one test per rule.
- [x] WHEN the reference deck is checked THE gate SHALL pass with no violations.
- [x] WHEN repairs run out THE deck SHALL stop at review as blocked, never as approved.
- [x] WHEN a `pedro` deck is generated THE gate SHALL not run and its behavior SHALL equal the baseline.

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

Copy rules, visual rules, repair and the profile switch built.

## Files Touched

- `backend/src/rag_backend/domain/constants/slop_rules.py` (codes and fixes), `domain/slop_copy.py` (copy rules)
- `backend/src/rag_backend/application/services/carousel/slop_gate.py`, `claims_gate.py`, `claims_policy.py`
- `backend/src/rag_backend/application/services/carousel/content_gate_repair.py`, `content_gate_repair_flow.py`, `content_gate_repair_parity.py`, `revision_scope.py`
- `backend/src/rag_backend/infrastructure/external/playwright_slop.py`, `playwright_etiqueta.py`
- `backend/src/rag_backend/application/services/carousel_template/etiqueta/compositions.py` (body at most half the heading)
- `docs/design/business-profiles/README.md`

## Test Evidence

- `backend/tests/features/slop_gate.feature`
- `backend/tests/unit/domain/test_slop_copy.py`, `backend/tests/unit/application/test_slop_gate.py`
- `backend/tests/integration/test_slop_gate_export.py` (real Chromium, one seeded violation per visual rule)
- Full backend suite after the review fixes: 10,594 passed, 2 skipped. 24 of 24 static gates pass. Mutation: CI only.

## QA Report

Round 1 (independent): WARN, no blockers. Fixed: translations left behind by a repair, the unreliable heading rule, patterns on the slide element itself, English banned phrases, missed and over-eager "not just" forms, revisions that were not told about generic wording, captions without claim rules, weak tests. Round 2 (independent, fixes only): WARN, no blockers; the personal repair was identical on 1,500 random decks. Fixed: contrast patterns that blocked ordinary sentences, an unchanged translation taken as new, English that followed a replaced draft, and the text a failed repair goes back to. These last fixes were not reviewed again.

Accepted: a Portuguese fix that only arrives in the last round is dropped, since nothing is left to translate it; some "not X but Y" variants pass; three one-word sentences also match a real list ("RG. CPF. Certidão."), which reads better with commas; images and drawn labels are not judged.

## Decision Log

- The copy rules run inside the claim check, so every approval and edit that checks claims checks them too. There is no second gate and no stored verdict.
- The profile's choice and its banned phrases are frozen in the carousel's state when it starts.
- With the gate on, a banned phrase is reported by this gate and not by the claim rules, because this one names the field and the repair loop can rewrite it.
- The visual rules read computed styles in the export browser. The template draws every slide, so a finding means the template or a style override changed; the export stops and nothing is rewritten.
- A heading blocks only when it is a known empty one. One without a word of the topic, the sources or the opening is a warning: in review it stopped 8 of 24 ordinary headings and missed 14 of 20 generic ones, so it cannot be a gate. This narrows the ticket's rule.
- When the repair changes the meaning of a Portuguese field, the English is translated again; if that fails, both go back and the deck stays blocked.
- A three-item list counts only as three one-word sentences. A list of three real things is ordinary.
- The caption and the posts are checked for banned phrases only.
- The template broke the heading rule for long titles over short text, so its body and list notes are now at most half the heading.

## Blockers

None.

## Final Summary

Pending.
