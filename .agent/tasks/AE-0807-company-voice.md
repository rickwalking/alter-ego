# AE-0807 — A company's slides reach the voice limit before the review

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0807-company-voice
Created: 2026-12-30
Updated: 2026-12-30

## Goal

The list slides of a company pass the voice check before a person reviews them about as often as those of the personal studio.

## Problem

The review of a carousel is held when a slide scores under 70 for its voice. The personal studio says such a slide
again, up to three times, before the review. A company with a profile file does not get these tries: the step needs a
prompt that its released pack does not have. The titles of the plan are stiff, a later step may not change them, and the
judge reads them with the text.

## Scope

- A new pack for companies with a file and one for companies made in the studio.
- The tries for companies with a file, with the limits on tries that exist.
- Titles in everyday words from the plan on, in both packs.
- A check, in code, that a new text keeps its names, its numbers and its rules, in the tries and in a correction held only
  by the voice.

## Non-Goals

- The judge, its limit and what it reads.
- More tries or more corrections than today.
- The prompt of the correction of the packs that exist.
- Carousels that exist: they keep the pack they were created with.

## Acceptance Criteria

- [x] WHEN a slide of a new company carousel scores under the limit THEN it SHALL be said again before the review, at most three times.
- [x] WHEN a new text loses or adds a name or a number THEN the text of before SHALL stay.
- [x] WHEN a company's plan is written THEN the prompt SHALL ask for titles in everyday words.
- [x] WHEN only the voice holds a slide THEN the names, numbers and rules of its correction SHALL be checked.
- [x] WHEN a slide of a new company carousel is corrected THEN the prompt SHALL ask that an order to the reader stays one, that
  nothing new is stated, that no legal or contract term is swapped, and that what one text does not say is not said of another.
- [x] WHEN a slide is said again THEN the prompt SHALL ask that an order to the reader stays one and that the text states nothing
  that neither the plan nor the text of before says.
- [x] WHEN a company is made in the studio THEN it SHALL get the same.
- [x] WHEN a carousel exists already THEN its prompts SHALL not change.
- [x] WHEN the judge reads a slide THEN its prompt and voice guide SHALL be the ones of before.
- [x] Measured before and after with real models, for both kinds of company.

- [x] WHEN a planned point comes with a title and a text THEN it SHALL be kept.
- [x] WHEN a law says "1 (um) ano" THEN a slide that says one year SHALL have its source.
- [x] WHEN a new text of a company loses a ban, a negation, a hedge, a condition, an exception, a limit or an obligation, or
  brings "always", "guarantees" or "never", THEN it SHALL be refused, count as a try, and the next one SHALL be told the word.
- [x] WHEN the same rule comes in other plain words of the list THEN the text SHALL be accepted.

## Gherkin Scenarios

- `backend/tests/features/company_voice_ae0807.feature`

## Implementation Plan

1. Packs `business/v6` and `studio/v2`; the profiles of new carousels name them.
2. Both packs are among those whose low slides are said again.
3. Measure with real models and the local test database, read-only.

## Decision Log

- 2026-12-30: companies were skipped because the tries came with the personal modes of AE-0784 and only their pack had the
  prompt. No decision was found against tries for companies, and AE-0801 gave them to companies made in the studio.

## Progress Log

- 2026-12-30: ticket created.
- 2026-12-30: two faults found while measuring. The planner sometimes gives a point as a title and a text, and the point
  was dropped, so the slide had no facts. The claims check did not read "1 (um) ano" as one year.
- 2026-12-30: a first round kept names and numbers but turned one ban into a check, so the new texts forbid that. The
  company with a file was measured again.
- 2026-12-30: that was only asked for in the prompt, so code checks it now, in both languages. Measured again for both kinds.
- 2026-12-30: the correction no longer tells a slide afresh. It made up statements, and the prompt of before corrected
  nearly as many. The prompt of the tries got two rules against new statements. Measured again.
- 2026-12-30: the prompt of before made up statements too, because it told the model to write statements. The two packs have
  their own correction prompt now, and it was measured with two wordings.

## Files Touched

- `backend/src/rag_backend/agents/prompts/` (`business/v6`, `studio/v2`, their packs)
- `backend/src/rag_backend/application/services/carousel/` (`slide_fix_*`, `outline_normalize.py`, `outline_by_mode.py`)
- `backend/src/rag_backend/domain/claim_figures.py`, `kept_rules.py`, `constants/rule_words_*.py`

## Test Evidence

See `.agent/reports/AE-0807.dev-summary.md`.
