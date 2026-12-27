# AE-0730 — The reviewer never asks for another number of slides

Status: Review
Tier: T1
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0730-fixed-number-of-slides
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person can follow everything the final review asks for.

## Problem

On a live test the reviewer asked twice, in both rounds, to split two slides. The editor changes the words of a slide and cannot split one, so the only way on was the written reason.

## Scope

- The prompts of the final review: the first review and the ones after it.

## Non-Goals

- Adding or splitting slides in the editor.
- The scores of the drafts.

## Acceptance Criteria

- [x] WHEN the final text is reviewed THE reviewer SHALL be told that the slides are fixed and to ask for changes of words only.
- [x] WHEN an earlier review asked for a split THE next one SHALL judge the slide as it is now.

## Gherkin Scenarios

- `backend/tests/features/fixed_slides_ae0730.feature`

## Progress Log

- 2026-12-27: found in a live test of the final review.
- 2026-12-27: built. Tests, gates and the Python 3.11 import pass; in review.
