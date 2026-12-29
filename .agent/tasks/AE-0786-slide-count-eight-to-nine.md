# AE-0786 — A carousel reportedly went from 8 to 9 slides

Status: Done
Tier: T1
Priority: Low
Type: Bug
Area: Cross-cutting
Owner: Unassigned
Agent Lane: developer
Branch: fix/ae-0783-review-says-what-is-wrong
Kanban Card: TBD
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Find out whether a carousel can get another number of slides than the one chosen.

## Problem

A test report said that a carousel asked for with 8 slides came out with 9.

## Scope

- Reproduce or explain it from the code and the stored data. Fix only if confirmed.

## Non-Goals

- A change of the default number of slides.

## Acceptance Criteria

- [x] The report is confirmed or explained with evidence.

## Gherkin Scenarios

None: no behaviour changed.

## Delta

### ADDED

- None.

### MODIFIED

- None.

### REMOVED

- None.

## Affected Areas

- None: no change.

## Dependencies

- Blocks:
- Blocked by:
- Related: AE-0783

## Implementation Plan

1. Compare what was chosen, stored and made.

## QA Checklist

- [x] Acceptance criteria validated

## Progress Log

### 2026-12-28

Not confirmed. See Test Evidence.

## Files Touched

This ticket only.

## Test Evidence

- The pictures of the form taken right before the creation show 9 slides, which is the
  default of the opinion format. The log of the test has no change of that field.
- Both carousels of that test are stored with 9 slides and have 9.
- Another carousel of the same format, asked for with 8, is stored with 8 and has 8.
- In the code the number of the form is sent, stored and used as it is.

## QA Report

Not needed: no code changed.

## Decision Log

- No change. The report took the number asked for to be 8.

## Blockers

None.

## Final Summary

Not confirmed: the carousel was asked for with 9 slides and has 9.
