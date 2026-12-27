# AE-0734 — Finishing in the editor approves the corrected words

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0734-editor-finish
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person who corrects a held slide in the editor can go on.

## Problem

On the live site a content review was held by a repeated text. After correcting it in the editor and choosing to finish and continue, the run failed with `presentation_validation_blocked`. The request checks the corrected slides, but the workflow then checked the words from before the correction, except for a company with claim rules.

## Scope

- The workflow checks an approval against the slides sent with it, in every studio.

## Non-Goals

- The voice score of a personal carousel, which still holds it until the slide is scored again.
- The automatic fix of a low voice score.

## Acceptance Criteria

- [x] WHEN an approval brings corrected slides THE workflow SHALL check those words and go on.
- [x] WHEN the slides sent are still wrong THE workflow SHALL refuse the approval.

## Gherkin Scenarios

- `backend/tests/features/finish_corrected_slides_ae0734.feature`

## Progress Log

- 2026-12-27: found while recording the demonstration on the live site.
- 2026-12-27: full local run done; pull request opened.
