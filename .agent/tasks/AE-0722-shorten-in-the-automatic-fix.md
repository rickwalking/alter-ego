# AE-0722 — Shorten an over-long rewrite in the automatic fix instead of dropping it

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0722-shorten-in-fix
Created: 2026-12-26
Updated: 2026-12-26

## Goal

The automatic fix keeps a good rewrite when only its length is wrong.

## Problem

On the live site a slide with a low voice score was rewritten five times in nine minutes and nothing was kept. The first rewrite raised the score from 40 to 73, enough to pass, but its heading was over the limit, so the whole text was dropped. All five attempts broke the same limit: it also counts the emphasis marks, which the request does not say, and the next attempt was not told why the last one was dropped. The attempts were written to the log only at the end, so nobody could follow the fix.

## Scope

- A rewrite with a field over its limit goes through the shortening step drafting already uses, once, before its voice is judged.
- When a dropped rewrite was too long, the next attempt gets the limit and the length.
- Each attempt is logged when it ends.

## Non-Goals

- The limits, the voice floor and the number of attempts.

## Acceptance Criteria

- [x] WHEN a rewrite breaks a length limit THE automatic fix SHALL shorten only the fields over their limit before judging it.
- [x] WHEN a rewrite fits its limits THE automatic fix SHALL NOT ask the shortening model.
- [x] WHEN a rewrite that is still too long is dropped THE next attempt SHALL get the limit and the length.
- [x] WHEN an attempt ends THE log SHALL have it before the next one starts.

## Gherkin Scenarios

- `backend/tests/features/shorten_in_fix_ae0722.feature`

## QA Checklist

- [x] Backend gates
- [ ] After the deploy: the automatic fix on the same live carousel

## Progress Log

- 2026-12-26: found in the live check; cause read from the attempt log of AE-0720.
