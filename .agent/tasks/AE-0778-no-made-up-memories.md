# AE-0778 — No text tells an experience the author never told

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0778-no-made-up-memories
Blocked-by: AE-0777
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Every memory, feeling, number and quotation in a carousel was told by its author or found by the research.

## Problem

Five test writers got memories and facts nobody gave, two of them after forbidding it twice. The writing prompt already
forbids it, so asking alone is not enough.

## Scope

- Fresh texts and the notes for the article are read once more, next to what the author told and the research found, before
  they are scored, translated and turned into the article.
- Only the made-up sentences are rewritten.
- A text changed on request is read the same way.

## Non-Goals

- Texts a person writes themselves.
- A false claim in the topic itself (AE-0779, with the corrections made at the research).

## Acceptance Criteria

- [x] WHEN a fresh text tells an experience nobody told THEN it SHALL be corrected before a person reads it.
- [x] WHEN a text tells nothing made up THEN it SHALL stay letter for letter.
- [x] WHEN a person picked the opening or asked for a sentence THEN it SHALL count as told.
- [x] WHEN the check fails THEN the texts SHALL go on as written and the failure SHALL be logged.
- [x] Tried with the real model.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/told_story_ae0778.feature`

## Implementation Plan

- One more read by the reasoning model, with an answer of only the texts that change.

## Decision Log

- 2026-12-28: a check after the writing instead of another line in the prompt, because the line was already there.
- 2026-12-28: a failed check does not stop the carousel; a person still reviews every slide.

## Progress Log

- 2026-12-28: built with tests, then tried with a real model by a second session.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/story_check.py`
- `backend/src/rag_backend/agents/text_revision.py`
- `backend/src/rag_backend/agents/prompts/carousel_story_check/`

## Test Evidence

See `.agent/reports/AE-0778.dev-summary.md`.
