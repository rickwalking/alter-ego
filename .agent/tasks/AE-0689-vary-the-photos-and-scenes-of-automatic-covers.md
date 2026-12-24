# AE-0689 — Vary the photos and scenes of automatic covers

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: developer
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0689-varied-covers
Kanban Card: TBD
Created: 2026-12-23
Updated: 2026-12-23

## Goal

Automatic covers differ from each other in clothes, pose, place and light.

## Problem

The autopilot sends the three newest library photos with every cover, so all 41 requests of December 2026 used the same three of nine photos. The owner wears a black jacket in two of them, and about 32 of the 40 covers show one. The direction it sends is only the carousel's title, and the prompt says nothing about clothes, pose or place. The "Mais ideias" prompt already asks for that variety, but only the website uses it.

## Scope

- Choose the photos by least recent use, from the whole library, and not two with the same clothes when there is another choice.
- Write a full scene for each automatic cover with the "Mais ideias" prompt, avoiding the clothes, pose and place of the latest covers.
- Tell the image model that the clothes follow the scene, and that the face, hair, skin tone and build follow the photos.

## Non-Goals

- Covers the owner asks for by hand: their photos and direction stay as chosen.
- The caps (AE-0687) and saved covers (AE-0688).
- Changing covers that exist.

## Acceptance Criteria

- [x] WHEN the library has more photos than one cover takes THE next covers SHALL use every photo before one is used again.
- [ ] WHEN another choice exists THE photos of one cover SHALL not all show the same clothes.
- [x] WHEN an automatic cover starts THE direction SHALL name clothes, a pose, a place and light, and SHALL differ from the latest covers in clothes, pose and place.
- [x] WHEN the scene cannot be written THE cover SHALL still be generated from the title, as today.
- [x] THE scene SHALL never name the person or describe their age, body or ethnicity.
- [x] WHEN the owner generates a cover by hand THE photos and the direction SHALL be the ones they chose.
- [x] THE photos and the latest covers SHALL be read only from the owner and company of the carousel.
- [ ] A run of real covers SHALL be shown to the owner before the release.

## Gherkin Scenarios

```gherkin
Feature: Varied automatic covers

  Scenario: Every photo gets its turn
    Given a library of nine photos
    When three automatic covers are generated
    Then each photo was used once

  Scenario: A different scene
    Given the latest cover shows a black jacket at a desk
    When the next automatic cover starts
    Then its direction asks for other clothes, another pose and another place

  Scenario: The scene cannot be written
    Given the text model does not answer
    When an automatic cover starts
    Then the cover is generated from the title
```

## Affected Areas

- Backend: automatic cover start, cover ideas service
- Database: where a cover's scene and a photo's clothes are kept; prefer no new column
- Tests: feature file, unit tests
- Docs: ADR-0027
- Prompts/LLM: new versions of the cover and ideas prompts; the old ones stay
- Observability: the scene call is traced like "Mais ideias"

## Dependencies

- Blocked by: AE-0687 (same code)
- Related: AE-0562, AE-0688, AE-0685, ADR-0027

## Implementation Plan

1. Scenarios, then the photo rotation.
2. The scene for each automatic cover, with the fallback to the title.
3. The new prompt version, then sample covers for the owner.

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [ ] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-23

Ticket created from the December covers. The owner asked to build it after AE-0687.

Implemented on top of AE-0687 (PR 414), now on main.

### 2026-12-24

A run on the live server found two defects, both fixed: every scene call timed out, and the documented preview command did not start.

## Files Touched

- Rules and prompts: `cover_photo_rotation.py`, `cover_scene_rules.py`, `cover_prompt_ideas_service.py`, `cover_prompt/v3`,
  `cover_generation/v2`, `cover_prompt_prompts.py`, `cover_generation_prompts.py`
- Storage: `carousel_cover_scene.py` (model), revision `a8b9c0d1e2f4`, `cover_history.py`
- Automatic cover: `carousel_cover_autostart.py`, `carousel_cover_scene.py` (editorial), `cover_preview.py` (editorial) and its command
  `scripts/cover_preview.py`
- Docs: ADR-0027

## Test Evidence

See `.agent/reports/AE-0689.dev-summary.md`.

## QA Report

See `.agent/reports/AE-0689.qa.md`.

## Decision Log

- The scene is written in the cover's background task, not in the run: at most two calls of 60 seconds each.
- A scene call asks for two ideas, not six like "Mais ideias". On the live server six ideas took the fast model about a minute, so
  every call ran into the first limit of 25 seconds; two ideas took 14 and 27 seconds.
- The two calls fit the two minutes of grace of a pending cover, so a cover that has not started keeps the whole bridge time.
- The preview command is `python -m rag_backend.scripts.cover_preview`. The first one, the editorial module itself, did not start: it
  hit the autopilot/editorial import cycle. The cycle is not changed here.
- Scenes are kept in a new table, `carousel_cover_scenes`, which production creates at startup.
- Failed generations count as a photo's use, so an unreadable photo does not stay first in line.
- A cover without a usable scene uses the title with the old image instruction (v1).
- Open: "the photos of one cover do not all show the same clothes". Nothing records what a photo shows. Reading it from the
  image would send the owner's photos to one more provider; asking the owner needs a photo library screen that does not exist. The
  rotation mixes the photos and the image instruction takes the clothes from the scene, but neither checks this.
- Open: the real covers for the owner. The owner decides when to generate them; the steps are in the dev summary.
- AE-0685 reached main during this work, so main was merged in and the company rule is applied: a carousel of another company
  gets no automatic cover, preview or sample.

## Blockers

None.

## Final Summary

Automatic covers rotate the whole photo library and get a written scene with new clothes, pose, place and light. Two criteria are open.
