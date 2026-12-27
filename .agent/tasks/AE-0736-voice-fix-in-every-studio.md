# AE-0736 — The fix button corrects a low voice score in every studio

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0736-voice-fix-for-everyone
Created: 2026-12-27
Updated: 2026-12-27

## Goal

The page recommends the automatic fix only where it can help.

## Problem

In a live run of a personal carousel the autopilot stopped on a voice score of 58 and said to use the automatic fix. The button answered that there was nothing to fix, because the fixer worked for companies only.

## Scope

- The fix button of the content step works for a personal carousel too, with the personal prompts the fixer already has.

## Non-Goals

- The fix runs only when a person asks for it. No carousel is rewritten by itself.
- The steps after the content step.

## Acceptance Criteria

- [x] WHEN a check holds a slide of a personal carousel THE fix button SHALL rewrite it and score it again.
- [x] WHEN no check holds a slide THE button SHALL ask no model.
- [x] WHEN a company uses the button THE result SHALL not change.
- [ ] Checked on the live site.

## Gherkin Scenarios

- `backend/tests/features/beta_rehearsal_ae0659.feature`

## Progress Log

- 2026-12-27: found while recording a live run.
- 2026-12-27: full local run done; pull request opened.
