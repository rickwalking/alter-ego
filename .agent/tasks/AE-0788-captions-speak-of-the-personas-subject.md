# AE-0788 — The texts of a persona speak of its own subject

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0788-captions-by-persona
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A caption, an outline and the slides written with a persona speak of that persona's subject, to its audience.

## Problem

The personal prompts say that the author builds with AI, give examples about software and end the caption with hashtags
about AI. A baker's caption compared a cake with "building with AI", and a gamer's ended with `#programacao`.

## Scope

- The outline, opening lines, slides and caption of a persona that is not the studio's own are asked for with prompts
  that assume no trade.
- The caption request names the topic and the audience of the carousel.

## Non-Goals

- Changing a released prompt, or any request made for the owner of the studio or for a company.
- Rewriting carousels that exist.

## Acceptance Criteria

- [x] WHEN a persona that is not the studio's own writes THEN no request SHALL give its author the trade of the owner.
- [x] WHEN its caption is written THEN hashtags and search words SHALL be about the subject of the slides.
- [x] WHEN the studio's own persona, no persona or a company writes THEN the requests SHALL stay as they were.
- [x] Tried with a real model for two personas.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/captions_by_persona_ae0788.feature`

## Implementation Plan

- A prompt pack of its own, chosen when the carousel is signed by another persona than the studio's.

## Decision Log

- 2026-12-28: the carousel keeps the personal pack in every other respect; only the files that are read differ.
- 2026-12-28: a carousel made before personas had an identity keeps today's prompts.

## Progress Log

- 2026-12-28: built, then tried with a real model by a second session.

## Files Touched

- `backend/src/rag_backend/agents/prompts/carousel_author/v1/`
- `backend/src/rag_backend/agents/prompts/packs/author/v1.yaml`
- `backend/src/rag_backend/domain/models/prompt_scope.py`
- `backend/src/rag_backend/application/services/carousel_template/prompts.py`

## Test Evidence

- `backend/tests/unit/agents/test_captions_by_persona_ae0788.py`
