# AE-0718 — Ask the second model when the writer is slow, and show states that are true

Status: Done
Tier: T2
Priority: Medium
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0718-reword-and-status
Created: 2026-12-26
Updated: 2026-12-27

## Goal

A person who works on a carousel gets an answer soon, and reads a state that is true.

## Problem

Six findings of the live check with real models and of the browser testers:

- A quarter of the requests for other words failed after a minute: the second model was asked only after the first had used all its time.
- While a step is made right after an approval, the workspace shows it as approved.
- A carousel that waits in line, or needs no pictures, says that 0 pictures are being made.
- An instruction for the writer was followed on some slides only: three later rewrites did not read it.
- When a text misses the voice score, the autopilot says it can be approved anyway. It cannot.
- A published company carousel can be edited and approved slide by slide. Only finishing says that its texts cannot change.

## Scope

- The order in which the writer asks its models.
- The state the workspace reads, and the progress it shows.
- What the later rewrites are told, and the reason the autopilot gives for a voice score.
- A notice when the editor opens a published company carousel.

## Non-Goals

- A longer time limit for the writer.
- Locking sizes or English texts of a published carousel.

## Acceptance Criteria

- [x] WHEN the first model is silent for 8 seconds or fails THE writer SHALL ask the second one too and give the first answer.
- [x] WHEN one model has answered THE writer SHALL stop waiting for the other.
- [x] WHILE a run is making a step THE workspace state SHALL say in progress, not approved.
- [x] WHILE a carousel waits in line, or WHERE no pictures have to be made, THE page SHALL not say that pictures are being made.
- [x] WHEN a draft is put in the studio's voice, shortened or repaired THE model SHALL read the writer's instruction, and the voice score SHALL not.
- [x] WHEN the voice score stops the autopilot THE reason SHALL name only what helps: the automatic fix or a rewrite.
- [x] WHEN a published company carousel with scored texts is opened THE editor SHALL say that its Portuguese texts can no longer change.

## Gherkin Scenarios

- `backend/tests/features/editor_waits_and_states_ae0718.feature`
- `frontend/tests/features/true-states-ae0718.feature`

## QA Checklist

- [x] Gates of the touched sides
- [x] In the testers' browser, except the instruction in later rewrites: that needs the real models after the deploy

## Progress Log

- 2026-12-26: written on top of AE-0716.

## Final Summary

Merged in #448 on 2026-12-26 (UTC) and live on production.
