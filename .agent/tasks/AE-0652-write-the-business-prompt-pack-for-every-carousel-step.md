# AE-0652 — Write the business prompt pack for every carousel step

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Prompts/LLM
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

Every LLM step of an insurance carousel speaks for the insurance profile.

## Problem

Hook, outline and content prompts mention AI news and developers. Repair, translation and refinement prompts can bring that niche back late in the run, after a clean draft.

## Scope

- `business/v1`: hook, outline, content, caption, persona evaluate and enforce, translation, refinement, autofix, gate repair, owner retry and rubric judge.
- Institutional voice: no first-person singular, no experience, testimonial, client or number that is not in a source.
- Ask for one concrete object and one consequence per slide. List the profile's clichés as forbidden.
- The model returns an object key and label text for the illustration, not an image prompt.

## Non-Goals

- Blog, chat and LinkedIn prompts.
- Changing model routing.

## Acceptance Criteria

- [ ] WHEN any step of a business carousel renders a prompt THE prompt SHALL come from `business/v1`; a test walks all steps including repair and retry.
- [ ] WHEN the pack is scanned THE denylist SHALL find no technology niche or personal identity terms.
- [ ] WHEN the output is parsed THE payload SHALL satisfy the official schema, including `long_form_notes` and sources.
- [ ] WHEN the same pack runs with a fictional retail profile THE prompts SHALL contain no insurance terms.
- [ ] WHEN 5 briefs run 2 times each THE dev summary SHALL report schema pass rate, blocks, repairs and cost.

## Gherkin Scenarios

```gherkin
Feature: Business prompt pack
  Scenario: Repair stays in the profile
    Given a seguros-de-vida deck blocked by a gate
    When the repair prompt runs
    Then it comes from the business pack and contains no AI-news instruction

  Scenario: The pack is not tied to insurance
    Given a fictional retail profile on the business pack
    When its prompts are rendered
    Then they contain no insurance terms

  Scenario: No invented experience
    Given a source without testimonials
    When content is generated
    Then an output with a testimonial is blocked
```

## Affected Areas

- Backend, Prompts/LLM, Tests, Observability

## Dependencies

- Blocks: AE-0654, AE-0655
- Blocked by: AE-0650, AE-0651
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Prompts with a README per version.
2. Step coverage test.
3. Small paid evaluation, budget approved first.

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
