# AE-0655 — Block unsupported life insurance claims

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0655-claims-gate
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

Rules, sources, approvals and the judge's source passages built.

## Files Touched

- `backend/src/rag_backend/domain/life_insurance_claims.py` (the rules)
- `backend/src/rag_backend/application/services/carousel/claims_policy.py` (sources and rules at the start)
- `backend/src/rag_backend/application/services/carousel/claims_gate.py`, `final_review_claims.py` (approvals)
- `backend/src/rag_backend/modules/business_profile/infrastructure/shipped_sources/` (Lei 15.040 in parts)
- `backend/src/rag_backend/agents/prompts/carousel_rubric/v2/`

## Test Evidence

- `backend/tests/unit/domain/test_life_insurance_claims.py`
- `backend/tests/unit/application/test_claims_gate.py`
- `backend/tests/features/life_insurance_claims.feature`
- Full backend suite: 10,414 passed, 2 skipped. 24 of 24 static gates pass. Mutation: CI only.

## QA Report

Round 1: FAIL. Decks blocked for a citation or a caption could not be reworked, correct sentences were blocked, and plain promises and wrong deadlines passed. All fixed.

Round 2: WARN, no blockers. On 173 fresh sentences, many written to evade the rules, 8% of the correct ones were blocked and 62% of the wrong ones passed; deadlines tied to a cited article did well (2 of 18 missed). Fixed after it: the outline retry names the refused citation, art. 126 ships with the law, another law's article is refused, and one slow pattern. Left: an approval at final review that carries an edit is refused until the edit is saved.

The rules catch known wording and wrong deadlines. They do not show that a deck is free of promises; the person who approves it does.

- Round 3 (independent, fixes after round 2): WARN, no blockers. Fixed: right citations of a pasted law refused, promises with "promete", deadlines in years read as ages, "paga qualquer pessoa indicada", names of codes, slow repeated input, passages cut for the judge. The full suite with these fixes ran on the AE-0656 branch: 10,467 passed, 2 skipped.

## Decision Log

- The rules, the forbidden phrases and the sources are frozen in the carousel's state when it starts. Every approval from content on checks the current words, so there is no stored verdict to go stale.
- The law ships with the profile. A fetched page is cut at 10,000 characters and a prompt keeps 10,000 of each source, so the life insurance chapter would never reach the model. It is cut into six parts that each fit.
- A slide's article must exist in the part it cites. Citations are settled when the outline is read, because no later step can change one: a wrong source moves to the part that holds the article, and an article no part holds is asked for again.
- Handwritten labels are checked at the outline too; a refused one is left blank.
- Promise and coverage wording counts only when affirmed, so "o seguro não cobre tudo" passes. The sentences that must pass and must fail are in `backend/tests/unit/domain/claim_sentences.py`, and every line of the shipped law must pass.
- Deadlines are compared by number and unit with the article the slide cites.
- The caption and LinkedIn posts are warnings until the final approval, which checks the saved text, because that is where they can be edited. The blog is not part of the deck; AE-0658 checks it before publication.
- Claims show in `presentation_validation` only. The content gate's report drives a field-by-field repair, which cannot fix a claim; a rework drafts the slide again.
- Whether a passage supports a slide is a judgement, so the quality judge reads the cited article next to the deck and scores it. It never clears a broken rule. The criterion itself comes with the profile's rubric (AE-0656).
- The disclaimer is required when the profile is checked at startup. Human approval already is: the autopilot stops at the final review.
- An allowed page that redirects elsewhere is still read; the redirect is only checked for private addresses.

## Blockers

None.

## Final Summary

Pending.
