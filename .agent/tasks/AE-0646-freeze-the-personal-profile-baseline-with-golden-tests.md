# AE-0646 — Freeze the personal profile baseline with golden tests

Status: In Development
Tier: T2
Priority: High
Type: Chore
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0646-personal-baseline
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

- [x] WHEN the inventory is complete THE document SHALL list each caller with its prompt domain, version constant and class, and none marked unknown on the carousel path.
- [x] WHEN a golden input is rendered twice THE output SHALL be identical (dates and ids injected).
- [x] WHEN one word of a legacy prompt, the CTA copy or slide CSS changes THE golden test SHALL fail; a seeded change proves it.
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

Development started. Baseline, identity scanner and inventory added; no file under `backend/src` changed.

## Files Touched

- `docs/plans/business-profile-inventory.md`
- `backend/tests/support/personal_baseline/`, `backend/tests/support/identity_scan.py`
- `backend/tests/snapshots/personal/`
- `backend/tests/unit/application/test_personal_baseline.py`
- `backend/tests/unit/scripts_ci/test_business_profile_inventory.py`

## Test Evidence

- `uv run pytest tests/unit/application/test_personal_baseline.py`: 21 passed on Python 3.13. The 20 baseline and scanner tests also passed on 3.11, before the inventory test was added.
- Seeded changes caught: one prompt word, the follow CTA, one CSS property, one prompt file, a removed source.

## QA Report

Pending.

## Decision Log

- Prompts are captured from the real agents with a recording model, so instruction, rubric and template are frozen together.
- New prompt files and versions are allowed; changed or removed ones fail. Later tickets can add packs without touching this baseline.
- Tests never rewrite the files; `python -m tests.support.personal_baseline` does.

## Blockers

None.

## Final Summary

Pending.
