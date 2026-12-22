# AE-0646 — Freeze the personal profile baseline with golden tests

Status: Intake
Tier: T2
Priority: High
Type: Chore
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-01
Created: 2026-12-22
Updated: 2026-12-22

## Goal

Any later change to the personal carousel output fails a test.

## Problem

The refactor touches prompts, policy, theme and renderer. Nothing today pins their combined output for the personal profile, so a regression would be found on Instagram.

## Scope

- Inventory every `render_prompt` and `get_system_prompt` caller, prompt in Python, skill file, theme or image-style keyword table and frontend default. Classify each as core, profile data or frozen legacy. Save it as `docs/plans/business-profile-inventory.md`.
- Golden files for `news_analysis`, `pov` and `pov_news`, PT and EN: rendered prompts, resolved policy, theme and slide HTML from fixed inputs with no LLM call.
- A denylist scanner that finds personal identity (name, handle, site, tagline, avatar) in a rendered deck. Later tickets reuse it.

## Non-Goals

- Any production behavior change.
- Comparing LLM text for equality.
- Pixel comparison of generated artwork.

## Acceptance Criteria

- [ ] WHEN the inventory is complete THE document SHALL list each caller with its prompt domain, version constant and class, and none marked unknown on the carousel path.
- [ ] WHEN a golden input is rendered twice THE output SHALL be identical (dates and ids injected).
- [ ] WHEN one word of a legacy prompt, the CTA copy or slide CSS changes THE golden test SHALL fail; a seeded change proves it.
- [ ] No public or user-visible behavior change; `.feature` waived, pending reviewer and QA sign-off.

## Gherkin Scenarios

Not required: golden tests and tooling, with no public or user-visible behavior change. Affected gates: backend test and coverage. The seeded-violation tests are in the acceptance criteria. Needs reviewer and QA sign-off.

## Affected Areas

- Backend, Tests, Docs

## Dependencies

- Blocks: AE-0647
- Blocked by: none
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Write the inventory.
2. Add fixtures and goldens under `backend/tests/snapshots/`.
3. Add the denylist scanner with its seeded-violation test.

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
