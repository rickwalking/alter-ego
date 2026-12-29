# AE-0773 — Titles without marks in the slide editor

Status: Review
Tier: T1
Priority: Low
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: fix/ae-0773-plain-titles
Created: 2026-12-28
Updated: 2026-12-28

## Goal

The editor shows the title of a carousel without the marks of its bold words.

## Problem

- A title such as "Um **GET** basta." shows its asterisks in the bar of the editor and in the pictures of other carousels.

## Scope

- Both places use the rule of the other screens for titles.

## Non-Goals

- Changing the stored title.

## Acceptance Criteria

- [x] WHEN a title has marks THEN the bar and the list of other carousels SHALL show it without them.

## Gherkin Scenarios

- `frontend/tests/features/slide-editor-ae0710.feature`

## Repro Steps

1. Open the editor of a carousel whose title has a bold word.

## Progress Log

- 2026-12-28: fixed; waits for the open changes to the same files before its pull request.

## Files Touched

- `frontend/src/modules/slide-editor/components/editor-top-bar.tsx`, `picture-list.tsx`

## Test Evidence

See `.agent/reports/AE-0773.dev-summary.md`.
