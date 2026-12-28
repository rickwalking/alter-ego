# AE-0764 — A person's own words pass the voice score in every studio

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Branch: feat/ae-0764-own-words-pass
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A text that a person wrote by hand is not held for its voice score, in the personal studio as in the company studios.

## Problem

- In the personal studio the voice score also holds a slide the owner rewrote, so the owner cannot approve their own words.
- In every studio the autopilot and the retry still count that score, although the approval lets the text by.

## Scope

- The rule of AE-0682 holds in every studio.
- The autopilot and the retry follow the same rule as the approval.

## Non-Goals

- Lowering the minimum voice score, or skipping it for a text the models wrote.
- The claim, wording and format rules: they hold as before. A personal carousel has no claim or wording rules: the banned
  phrases of its persona only reach the models and the voice judge. So a banned phrase in the owner's own text passes.

## Acceptance Criteria

- [x] WHEN the owner rewrites a slide of a personal carousel THEN its voice score SHALL NOT stop the approval.
- [x] WHEN a slide was not rewritten by a person THEN its voice score SHALL hold as before, in every studio.
- [x] WHEN the models write over a person's words THEN the score SHALL hold again.
- [x] WHEN a low score is of a person's text THEN the autopilot SHALL go on, and SHALL NOT wait for a new score of it.
- [x] WHEN the owner retries a stopped carousel THEN the reason SHALL not name the score of a person's text.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/person_text_passes_voice_ae0682.feature`
- `backend/tests/features/own_words_autopilot_ae0764.feature`
- `backend/tests/features/slides_step_ae0742.feature`

## Implementation Plan

- Mark a rewritten slide in every studio, not only on a deck with claim rules.
- Give the autopilot and the retry the slides a person wrote, and leave their scores out.

## Decision Log

- 2026-12-28: the owner approved it for the personal studio.
- In the editor the pictures now start as soon as the held slide is rewritten; the text is not judged again first.
- One changed Portuguese word makes the slide a person's text, as in the company studios since AE-0682.
- An opinion carousel is approved without a score only when a person wrote every slide.
- The decision record of the dashboard autopilot said that such a text stops the autopilot. It is updated.

## Progress Log

- 2026-12-28: built.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/claims_approval.py`, `domain/persona_score.py`
- `backend/src/rag_backend/modules/autopilot/` (snapshot, policy, driver), `modules/editorial`, `modules/generation_queue`
- `docs/decisions/0037-dashboard-autopilot.md`

## Test Evidence

- `backend/tests/unit/agents/test_person_text_passes_voice_ae0682.py`
- `backend/tests/unit/modules/autopilot/test_own_words_gate_ae0764.py`
- `backend/tests/integration/test_own_words_autopilot_ae0764.py`
- Mutation: CI only.

## QA Report

See `.agent/reports/AE-0764.qa.md`.

## Final Summary

Pending.
