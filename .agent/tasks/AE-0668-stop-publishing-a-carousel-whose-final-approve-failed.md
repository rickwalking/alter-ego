# AE-0668 — Stop publishing a carousel whose final approve failed

Status: Intake
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: TBD
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A carousel is published only when its final review is really approved.

## Problem

Publish now, from the site or Telegram, approves the final review and then publishes. When the approve run hits an unexpected error, the run wrapper marks the row `failed` and does not raise, so the editorial driver returns `applied` and the carousel is posted. Found by the AE-0649 QA; present on `main` before the business profiles work.

## Scope

- After the approve run, read the carousel again and treat it as approved only when it is `approved_for_publish`.
- The same check for schedule, from the site and from Telegram.

## Non-Goals

- Changing how a failed run is marked or retried.

## Acceptance Criteria

- [ ] WHEN the final approve fails inside its run THE site SHALL answer 409 `final_review_approve_refused` and nothing SHALL be posted.
- [ ] WHEN it fails from Telegram THE owner SHALL get the refusal message and nothing SHALL be posted or scheduled.
- [ ] WHEN the approve succeeds THE carousel SHALL be published as today.

## Repro Steps

1. Put a carousel at final review and make the workflow graph raise on resume.
2. Publish it now from the site.
3. The answer is 200 `published`; the row is `failed` and not approved.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

- Related: AE-0649

## Progress Log

### 2026-12-22

Ticket created.

## Files Touched

Pending.

## Test Evidence

Pending.

## QA Report

Pending.

## Blockers

None.
