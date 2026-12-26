# AE-0711 — Keep readable text when the automatic fix gains only a few points

Status: Review
Tier: T1
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0711-keep-readable-text
Created: 2026-12-26
Updated: 2026-12-26

## Goal

The automatic fix replaces a company's text only when the slide passes or gets clearly better.

## Problem

On the live site on 2026-12-26, a title at 43 points was replaced twice for a few points more and still failed. Each version
read stiffer than the one before. The fix saved any copy with a higher voice score, even one point.

## Scope

- A copy that still fails only for its voice is saved when it gains at least 10 points
- When nothing is saved, the answer names the checks of the text that stayed

## Non-Goals

- The personal studio's fixer, which never kept a copy for its score alone
- How the voice is scored

## Acceptance Criteria

- [x] A gain under 10 points keeps the text and its score, and the slide still counts as failing
- [x] A gain of 10 points or more is saved, so the next fix goes on from it
- [x] A copy that breaks fewer rules is saved as before

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None. Related: AE-0703.

## Progress Log

- 2026-12-26: Written and implemented after the live test of AE-0707.
- 2026-12-26: Independent review fixed; a test of the slide editor that failed at random was corrected. QA report added.
