# AE-0669 — Pin the content of released prompt packs

Status: Intake
Tier: T1
Priority: Medium
Type: Tooling
Area: Backend
Owner: Unassigned
Branch: feat/ae-0658-publication-guard
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A released prompt pack cannot change silently.

## Problem

Each pack has a digest, but it only goes to the trace. The rule that a released prompt file is never edited is not checked: an edit to `business/v1` passes every test and changes the text of carousels already frozen on that pack.

## Scope

- A test that compares the digest of every released pack with a recorded value.
- The failure message says to create a new version folder.

## Non-Goals

- Checking the digest at run time.
- Pinning the legacy prompts outside the packs.

## Acceptance Criteria

- [x] WHEN a file of a released pack is edited, added or removed THE test SHALL fail, proven by a seeded edit.
- [x] WHEN a new pack is added without a recorded digest THE test SHALL fail.
- [x] WHEN nothing changed THE test SHALL pass.

No public or user-visible behavior changes, so unit tests replace a `.feature` file.

## Affected Areas

- [ ] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

- Related: AE-0651

## Progress Log

### 2026-12-22

Ticket created.

## Files Touched

- `backend/tests/unit/agents/test_released_prompt_packs.py`

## Test Evidence

Six tests: the shipped packs match, and a seeded edit of a prompt, a seeded edit of a manifest, a removed pack and an unrecorded pack are each caught. Shipped in the AE-0658 pull request.

## QA Report

Pending.

## Blockers

None.
