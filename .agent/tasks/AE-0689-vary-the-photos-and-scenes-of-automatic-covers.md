# AE-0689 — Vary the photos and scenes of automatic covers

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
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

- [ ] WHEN the library has more photos than one cover takes THE next covers SHALL use every photo before one is used again.
- [ ] WHEN another choice exists THE photos of one cover SHALL not all show the same clothes.
- [ ] WHEN an automatic cover starts THE direction SHALL name clothes, a pose, a place and light, and SHALL differ from the latest covers in clothes, pose and place.
- [ ] WHEN the scene cannot be written THE cover SHALL still be generated from the title, as today.
- [ ] THE scene SHALL never name the person or describe their age, body or ethnicity.
- [ ] WHEN the owner generates a cover by hand THE photos and the direction SHALL be the ones they chose.
- [ ] THE photos and the latest covers SHALL be read only from the owner and company of the carousel.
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

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-23

Ticket created from the December covers. The owner asked to build it after AE-0687.

## Files Touched

Pending.

## Test Evidence

Pending.

## QA Report

Pending.

## Decision Log

Pending.

## Blockers

None.

## Final Summary

Pending.
