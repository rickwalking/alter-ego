# AE-0651 — Add the educational content mode and its contract

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0651-educational-mode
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

- `educational` content mode and an `educational_v1.yaml` contract. Roles on existing slide types, as in ADR-0021: hook, `overview` (summary), 3 `rule` (content), twist (optional), save, CTA. 7 or 8 slides, default 8.
- Every `rule` and twist slide carries a citation (source id and short label).
- The mode is enabled by the profile, and only `seguros-de-vida` enables it.

## Non-Goals

- New slide types.
- Changes to `hero_lower_third_v1` to `v4` or `pov_hook_v1`.

## Acceptance Criteria

- [x] WHEN an educational outline is built THE role order SHALL follow the contract, with no `news` role.
- [x] WHEN a rule slide has no citation THE contract gate SHALL block the deck.
- [x] WHEN PT and EN are generated THE roles, item counts and citations SHALL match.
- [x] WHEN an existing contract is loaded THE checksum SHALL equal the baseline.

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

Implemented. The outline sees each source under an id (S1, S2) and gives every slide a citation; a citation of a source that was never given is dropped. An outline that leaves a rule without a source is asked for again and never reaches its approval. The citation is stored once on the slide, outside the PT and EN copy. The `citation_missing` rule blocks a rule or twist slide without one.

## Files Touched

- `backend/src/rag_backend/agents/skills/carousel-pipeline/contracts/educational_v1.yaml`
- `backend/src/rag_backend/domain/citations.py`, the mode, role and contract constants
- the outline, localized slide, row extras and deck rule modules under `application/services/carousel/`
- `backend/tests/features/educational_mode.feature` and its tests
- `frontend/src/schemas/carousel.ts`, `publish-readiness.ts`

## Test Evidence

- Full backend suite in nine shards: all pass except one profile test that expected the personal profile to offer every mode; it now expects every mode but `educational`, and passes.
- Static gates: 23 of 24 pass (`pip-audit` waits for AE-0667). Integrity: no blockers.
- Frontend: types, lint, schema drift and the 83 tests of the touched areas pass.
- After QA round 1: `tests/unit/agents/test_outline_citations.py` covers the repeated request, the failure that is not cached, and a stored slide that gains its citation.
- After QA round 4: the text of an HTTP error page is no longer a source, and neither is an address without `http`. The research fetch is shared, so this also applies to personal carousels: a page that answers with an error is skipped, as an unreachable one already was.
- Mutation runs in CI only.

## QA Report

Pending.

## Decision Log

- The scope asked for 3 or 4 rules in 7 or 8 slides. The contract has three rules, and the twist is the optional eighth slide, as in the design reference deck. Four rules would also fit in 8 slides, but only without the twist; adding that shape is a contract change and waits for the owner.
- A missing citation is caught when the outline is generated, not at an approval gate: content revisions never change the outline, so a gap found later could not be repaired. The existing retry, repair and fallback calls handle it, and an outline that still lacks one fails its phase, which can be started again. The model is told which slides to fix, and a wrong slide count is refused the same way. A carousel without sources is refused when its workflow starts, because nothing adds sources later.
- One citation serves both languages, so they cannot name different sources.
- The slide fingerprint leaves out an absent citation, so no existing carousel is exported again.
- The studio does not offer the mode yet: the wizard follows the profile in AE-0657. The prompts that write the deck come in AE-0652 and the slide footer that shows the citation in AE-0653.
- The slide-1 photo picker was shown for every mode that is not news. It is now shown for the point of view modes only.

## Blockers

None.

## Final Summary

Pending.
