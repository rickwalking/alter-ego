# AE-0659 — Rehearse the beta presentation end to end

Status: In Development
Tier: T2
Priority: High
Type: Task
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0659-beta-rehearsal
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-12
Created: 2026-12-22
Updated: 2026-12-23

## Goal

The presentation runs twice in a row without help from a developer.

## Problem

The reference deck was hand-built. Until the real pipeline produces decks of that quality, there is nothing honest to show.

## Scope

- Playwright flow on the insurance deployment: enter a topic, approve each phase, export PT and EN.
- Five real insurance decks and two personal decks through the real pipeline. Insurance decks run on the insurance deployment; personal decks run on a non-production personal one.
- Move `seguros-de-vida` from `draft` to `beta` once every part it references exists and AE-0658 is merged.
- A one-page presenter script with a pre-generated deck as fallback.
- Results: time, cost, blocks, repairs and the owner's verdict per deck.

## Non-Goals

- Production publication.
- The 90-run evaluation (see AE-0665).

## Acceptance Criteria

- [x] WHEN the flow runs twice on a clean environment THE exports SHALL be produced both times with no manual fix.
- [ ] WHEN the five insurance decks are reviewed THE owner SHALL accept at least four on design without changes.
- [ ] WHEN a deck is shown in the presentation THE insurance company SHALL have approved its wording, recorded by role and date. Rejected decks are listed with the reason.
- [ ] WHEN all exports are scanned THE identity denylist and slop gate SHALL report zero.
- [ ] WHEN the two personal decks are compared with the baseline THE owner SHALL see no difference in style.

## Gherkin Scenarios

```gherkin
Feature: Beta rehearsal
  Scenario: Insurance deck from topic to export
    Given a presenter on the seguros-de-vida profile
    When they enter a topic and approve every phase
    Then PT and EN decks are exported and nothing is published

  Scenario: The model provider is down
    Given the provider fails during the rehearsal
    When the presenter opens the fallback deck
    Then a finished deck generated earlier is shown

  Scenario: Personal deck on its own deployment
    Given the personal deployment on the same release
    When the presenter generates a deck
    Then it uses the current style and voice
```

## Affected Areas

- Backend, Frontend, Tests, Docs

## Dependencies

- Blocks: AE-0660, AE-0661, AE-0662, AE-0663
- Blocked by: AE-0654, AE-0655, AE-0656, AE-0657, AE-0658, AE-0664
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Set up the environment.
2. Automate the flow.
3. Run, review and record.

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

### 2026-12-23

- `seguros-de-vida` moved to `beta`; a browser test walks a carousel from its topic to the files in both languages.
- Three carousels were walked through the studio on the real models, one at a time:

| Carousel | Result | Model calls |
|----------|--------|-------------|
| Payment deadlines (8th) | Files in both languages after a person corrected the text | 51 |
| Who receives without a designation (9th) | Two slides held by the voice check, fixed with the button; files in both languages after a person corrected the text | 64 |
| Forgetting to declare an illness (10th) | Failed: four slides held, one fixed in three uses of the button. No files | 71 |

- After the 9th: the button rewrites the slides the checks hold, reads the cited article and reopens the review.
- After the 10th: the button keeps its best rewrite between uses. No real run has checked this change yet.
- A person's edit cannot get a held slide approved either: AE-0682, which needs the owner's decision.
- Follow-ups: AE-0679 (review locked after a fix on a personal carousel), AE-0680, AE-0681.

## Files Touched

- `application/services/carousel/slide_fix_*.py`, `company_slide_repair.py`, `claims_gate.py`
- `modules/editorial/infrastructure/carousel_slide_fix.py`, `company_slide_fix.py`
- `agents/prompts/business/v3/`, the insurance profile
- `frontend/tests/e2e/company-rehearsal.spec.ts`, `frontend/playwright.company.config.ts`, company surfaces of the studio
- `docs/deployment/PRESENTER_SCRIPT.md`, `docs/deployment/COMPANY_DEPLOYMENT.md`

## Test Evidence

- The browser test passed twice in a row (`--repeat-each 2`, 2.4 minutes) on a local insurance deployment. The writer's
  answers were the recorded ones of the 9th carousel and the voice judge always passed, so this proves the flow, not the
  quality of the texts.
- `backend/tests/unit/api/test_company_slide_repair_ae0659.py`, `backend/tests/unit/application/test_slide_fix_rank.py`
- Full suites on 2026-12-23: 10,794 backend tests and 3,784 frontend tests passed. Mutation: CI only.

## QA Report

Two independent reviews on 2026-12-23. The first found one high and four medium defects, the second one medium and one
low; all are fixed and tested. The change that keeps the best rewrite came after the second review.

## Decision Log

- The company's answer to a held slide is a rewrite by the models, never a lower minimum score.
- A person's text without a new score still waits for the owner's decision (AE-0682).

## Blockers

- The insurance company's approval of the wording: name, role and date.
- Three more insurance decks and two personal decks need the owner's approval to use the models.

## Final Summary

The flow works end to end and twice in a row. The real models can still leave a deck held by the voice check, so the
presentation needs the finished decks as a fallback.
