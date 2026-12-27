# AE-0731 — A list is one idea for the reviewer

Status: Review
Tier: T1
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0731-lists-are-one-idea
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person can correct every point of the final review.

## Problem

After AE-0730 the reviewer no longer asks to split a slide, but on a live test it asked to reduce two slides to one subject. Both are lists of three points by design, and the text it reads does not say so.

## Scope

- The final text says which slides are lists, and the prompts of the final review say what that means.

## Non-Goals

- The company's own criteria, which stay as written.
- The scores of the drafts.

## Acceptance Criteria

- [x] WHEN a slide lists points THE reviewer SHALL be told so, with their number.
- [x] WHEN a list is judged THE number of its points SHALL not lower a score.
- [x] WHEN an earlier review called a list too many ideas THE next one SHALL let that go.

## Gherkin Scenarios

- `backend/tests/features/lists_are_one_idea_ae0731.feature`

## Progress Log

- 2026-12-27: found in a live test after AE-0730.
- 2026-12-27: full local run done; pull request opened.
