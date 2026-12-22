# AE-0652 — Write the business prompt pack for every carousel step

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Prompts/LLM
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0652-business-pack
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

- `business/v1`: hook, outline, content, caption, translation, voice guide, voice score and slide rewrite. The other repair, retry, refinement and rubric prompts are neutral and stay shared; they receive the pack's voice guide where they take one.
- Institutional voice: no first-person singular, no experience, testimonial, client or number that is not in a source.
- Ask for one concrete object and one consequence per slide. List the profile's clichés as forbidden.

## Non-Goals

- Blog, chat and LinkedIn prompts.
- Changing model routing.

## Acceptance Criteria

- [ ] WHEN any step of a business carousel renders a prompt THE prompt SHALL come from `business/v1`, or be a shared one that names no sector and no person; tests cover both, including repair and retry.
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
    Then it carries the business voice guide and contains no AI-news instruction

  Scenario: The pack is not tied to insurance
    Given a fictional retail profile on the business pack
    When its prompts are rendered
    Then they contain no insurance terms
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

Implemented, except the paid evaluation. Every writing step of a company carousel uses the pack: opening, plan, slides, caption, translation, voice guide, voice score and slide rewrite. The voice guide states the style of the frozen profile.

Found while writing it: a persona that leaves a style value out receives the author's own default, and a company carousel started with the personal persona would have taken its opinions and subjects. The company guide no longer reads those values from the stored persona. The rescore after an owner edit also resolved its input on its own and would have judged with the personal voice; it now uses the same pack.

QA round 1 failed it: company prompts still carried technology product names from the older contracts' rubric, past corrections of another author reached the drafts, and most of the wiring had no test. All fixed. The draft prompt now always carries the company voice guide, with or without a stored persona.

## Files Touched

- `backend/src/rag_backend/agents/prompts/business/v1/` and `packs/business/v1.yaml`
- `agents/persona_agent.py`, `agents/content_draft_agent.py`, `agents/prompts/pack_*.py`
- `domain/models/prompt_scope.py`, `domain/constants/prompt_packs.py`
- `phase_artifact_runner.py`, the slide fix modules and `carousel_slide_fix.py`
- `backend/tests/features/business_prompt_pack.feature` and its tests
- `docs/plans/business-profile-inventory.md`

## Test Evidence

- Static gates: 24 of 24 pass. Integrity: no blockers.
- Full backend suite in nine shards: 9942 passed, 2 skipped, none failed.
- `tests/integration/test_business_run_prompts.py` runs outline, drafts, scores, gate repair, translation and caption for both modes, with and without a persona, and scans every prompt. The pack was then removed from ten places, one at a time: the tests caught all ten.
- The full suite number above is from before the QA fixes; see the pull request for the last run.
- The paid evaluation (5 briefs, 2 runs each) has not run. It waits for budget approval, so no output of a real model has been judged yet.
- Mutation runs in CI only.

## QA Report

Pending.

## Decision Log

- Outline citation, gate field, copy budget and English retranslation repairs, the retry and revision notes, the copy refinement and the rubric judge stay shared. What made them personal was the voice guide put into them, so the pack replaces the guide and not the repairs. A test reads every shared file for sector and personal terms.
- The stored persona lends a company carousel its sample texts and past corrections, and only when its name is the profile's.
- The older contracts explain one rubric item with technology product names. They are frozen, so a company pack reads the shared items as the educational contract words them.
- A company pack has no fallback text. A missing style value stops the step.
- The object key and label text for the illustration moved to AE-0653: the library that defines the keys is built there.
- The block on an invented testimonial moved to AE-0655, whose rule set already lists testimonials. This pack only instructs against it.

## Blockers

None.

## Final Summary

Pending.
