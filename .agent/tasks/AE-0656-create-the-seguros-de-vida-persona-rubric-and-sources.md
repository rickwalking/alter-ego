# AE-0656 — Create the seguros de vida persona, rubric and sources

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0656-insurance-kit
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

- [x] WHEN the seed runs twice THE second run SHALL change nothing, and the "Pedro" persona row SHALL be identical before and after.
- [x] WHEN a topic is listed THE entry SHALL name at least one stored source passage.
- [ ] WHEN the insurance company approves the material THE approval SHALL be recorded here by role and date, with the version approved. Without it the ticket is not done.
- [x] WHEN approved text changes THE approval SHALL be asked for again.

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

### 2026-12-22 (built)

Starter kit file, seed, approval text, approval check and the persona default at create. The approval itself is open: it needs a named role at the insurance company.

## Files Touched

- `backend/src/rag_backend/modules/business_profile/`: kit file, kit models, `application/starter_review.py`, `infrastructure/starter_kit_files.py`, `infrastructure/starter_seed.py`, `bootstrap.py`, facade
- `backend/src/rag_backend/api/routes/carousels/create_persona.py`, `crud.py`
- `backend/src/rag_backend/scripts/profile_starter_kit.py`, `backend/src/rag_backend/api/dependencies/company_persona.py`, `application/tools/carousel/`
- `backend/tests/features/profile_starter_kit.feature` and its tests

## Test Evidence

- Full backend suite: 10,467 passed, 2 skipped. 24 of 24 gates other than mutation pass. Mutation: CI only.
- The seed command ran twice on a migrated Postgres database: created, then unchanged, with the "Pedro" row identical.

## QA Report

- Round 1 (independent): WARN, no blockers. Fixed: law text cut in the approval text, quality rules and persona settings outside the approval, missing labels in the reference deck, no company persona for chat carousels, a command missing from the production image, an incomplete sample about art. 86, a non-carousel default rubric counted as one. Moved: the studio's own default to AE-0657, the stored rows to AE-0658. Accepted: two seeds started at the same moment could both insert.

## Decision Log

- **One text to approve.** `python -m rag_backend.scripts.profile_starter_kit review` prints everything the company must read: voice, samples, fixed sentences, who signs, the reference deck with its handwritten labels, topics with the full articles they rely on, and the quality criteria with weights and minimums. An approval stores the hash of that text, so changing any of it makes the approval outdated.
- **No publishing without approval.** A profile with claim rules and `publication.enabled: true` stops the backend at startup unless the current text is approved. The personal profile has no claim rules and is not affected.
- **The seed only creates.** It never overwrites a row, so an edit made in the studio survives. The report says when a row differs from the release.
- **A company carousel created without a persona gets the company's.** An explicit null still means none, as for the rubric. A personal carousel still stores none.
- **The approval covers the text of this release, not later studio edits.** The studio may edit the stored persona, and the seed reports the difference. Each carousel still gets its own human approval. AE-0658 checks the stored rows before publishing.
- **The English deck is not part of this approval.** Only the fixed English sentences are; the reference deck has no full English version yet.
- **No Susep page is shipped.** The Susep page on personal insurance (read 2026-12-22, last changed 2024-12-13) is older than the law's start and describes suicide as equal to a personal accident, while art. 120 has a two-year rule. A model that reads both could cite the wrong one. The law answers all eight topics. Add a Susep page when one describes the new law.
- **The mark** was shipped with the etiqueta template (AE-0653).

## Blockers

The insurance company must name who approves the text, and that person must read it.

## Final Summary

Pending.
