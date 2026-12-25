# AE-0696 — Keep covers to the author's usual kinds of clothes

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: developer
Branch: fix/ae-0696-cover-clothes
Created: 2026-12-25
Updated: 2026-12-25

## Goal

The scene of a cover names only clothes of the author's usual, everyday kinds.

## Problem

The scene writer (AE-0689) picks the clothes freely. Its prompt gives examples of garments but no limit, so a scene can name
clothes outside the author's usual kinds, and the image follows it.

## Scope

- New prompt versions: `cover_prompt/v5` (automatic scene, follows v3) and `cover_prompt/v6` ("Mais ideias", follows v4).
- A server check that refuses a scene or an idea with other clothes, in Portuguese and English.

## Non-Goals

- Covers that exist, and the direction a person writes by hand.
- The image instruction and the fallback to the title.

## Acceptance Criteria

- [x] WHEN a scene or "Mais ideias" is asked for THE prompt SHALL list the usual kinds of clothes and those not allowed.
- [x] WHEN the clothes or the brief of a scene name other clothes, or a black jacket, THE server SHALL refuse it and take the next.
- [x] WHEN a word only looks like a garment ("vestido com uma camisa", "dressed", "saia da tela") THE server SHALL accept it.
- [x] WHEN no idea passes THE cover SHALL be generated from the title, as before, and no refused scene SHALL be stored or sent.
- [x] WHEN an idea of "Mais ideias" names other clothes THE server SHALL drop it.

## Gherkin Scenarios

- `backend/tests/features/cover_clothes_ae0696.feature`

## Repro Steps

1. The text model answers a scene whose clothes are outside the usual kinds.
2. The scene is accepted and sent to the image service.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

- Related: AE-0689, AE-0691

## Progress Log

### 2026-12-25

Ticket created and implemented.

## Files Touched

- `cover_scene_rules.py`, `cover_ideas_parsing.py`, `cover_clothes.py` (constants), `cover_prompt/v5`, `cover_prompt/v6`, ADR-0027

## Test Evidence

See `.agent/reports/AE-0696.dev-summary.md`.

## QA Report

Pending.

## Decision Log

- The clothes field must name a usual garment and no other one. A list of forbidden garments alone would let an unlisted one pass.
- The brief and the pose are free text, so there only the list of other garments applies.
- A doubtful text is refused: the next idea is taken, and the last resort is the title.

## Blockers

None.
