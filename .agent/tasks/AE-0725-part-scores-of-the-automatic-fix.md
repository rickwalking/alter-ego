# AE-0725 — No part scores of an earlier text after the automatic fix

Status: Done
Tier: T1
Priority: Medium
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0725-fix-timings
Created: 2026-12-26
Updated: 2026-12-27

## Goal

Every stored voice score is about the text on the slide.

## Problem

When the automatic fix rewrites a slide, it stores the new overall score and keeps the five part scores of the old text. Of 1,701 stored scores, 71 have an overall more than 10 points from the mean of their parts, and 65 of those are explained by this. No page shows the parts, so the harm is to whoever reads the stored scores.

Two small finds go with it: the footer of the English privacy page has no language mark, so a screen reader reads it with the visitor's language, and the model routing guide gives time limits that are not the ones in the code.

## Scope

- The automatic fix drops the part scores when the text they judged changed.
- The footer of both privacy pages carries the language of the page.
- The time limits in `docs/backend/llm-model-routing.md` match the code.

## Non-Goals

- The scores already stored.
- The number of attempts, the models and the voice floor.

## Acceptance Criteria

- [x] WHEN the automatic fix scores a new text THE slide SHALL have its overall and none of the old part scores.
- [x] WHEN the Portuguese text did not change THE slide SHALL keep its part scores.
- [x] WHEN no score comes back THE slide SHALL keep the old score as a whole, marked for a new one.
- [x] WHEN a privacy page is shown THE footer SHALL carry the language of the page.

## Gherkin Scenarios

- `backend/tests/features/fix_part_scores_ae0725.feature`
- `frontend/tests/features/public-privacy-page.feature`

## Progress Log

- 2026-12-26: where the time of the automatic fix goes, from 267 traced model calls of two weeks: 40% rewriting on the fast model (median 53 s), 45% rewriting on the reasoning model (median 158 s), 12% judging. Almost all of a rewrite is the model's thinking. The voice score reached 70 in 49 of 73 fast rewrites and in 25 of 36 reasoning rewrites. The pairs are matched by time, so they are approximate, and the reasoning model only gets slides the fast one did not fix. No extra logging is needed.

## Final Summary

Merged in #452 on 2026-12-26 (UTC) and live on production.
