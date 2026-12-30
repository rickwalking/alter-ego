# AE-0787 — Words a slide does not draw hold nothing

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0787-undrawn-texts
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A carousel is never held for words that no reader can see.

## Problem

The last slide draws only its closing sentence. The voice check also judged the title and the text written for it. Two
carousels were held for them (scores 40 and 59), and a person could not see which words were meant.

## Scope

- The voice of the last slide is its own closing sentence and the texts added to it. Without them it gets no score.
- A carousel already held for unseen words goes on without a new run.
- The fix of a slide does not ask the voice judge about a slide without words of its own.

## Non-Goals

- The claim and wording rules: the unseen words can still reach the caption and the article.
- Not writing those texts at all.

## Acceptance Criteria

- [x] WHEN the last slide has no words of its own THEN it SHALL get no voice score and hold nothing.
- [x] WHEN it has a closing sentence of its own or an added text THEN those SHALL be judged.
- [x] WHEN a stored low score is of unseen words THEN it SHALL no longer hold the approval, the fix or the autopilot.
- [x] WHEN another slide is under the minimum THEN the carousel SHALL be held as before.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/undrawn_texts_ae0787.feature`

## Implementation Plan

- One function says which words of a slide are its voice; the gate leaves out slides that have none.

## Decision Log

- 2026-12-28: every template draws the last slide the same way, so the rule follows the kind of slide.

## Progress Log

- 2026-12-28: built with tests, then tried with a real model by a second session.
- 2026-12-30: joined with main. A test of the content modes expected the last slide to be said again too; it now expects
  the seven other slides, and the last one unchanged and without a score.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/persona_slide_scoring.py`
- `backend/src/rag_backend/application/services/carousel/claims_approval.py`
- `backend/src/rag_backend/application/services/carousel/slide_fix_targets.py`
- `backend/src/rag_backend/application/services/carousel/slide_fix_loop.py`

## Test Evidence

- `backend/tests/unit/application/test_undrawn_texts_ae0787.py`
- `backend/tests/integration/test_studio_mode_prompts_ae0784.py`
