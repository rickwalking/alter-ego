# AE-0701 — Run two carousels at once

Status: Done
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Branch: feat/ae-0701-two-at-once
Created: 2026-12-25
Updated: 2026-12-27

## Goal

A long automatic carousel no longer makes a company wait until it ends.

## Problem

The worker runs one job at a time (ADR-0026). Even with a line per company (AE-0700), a company can wait up to 40 minutes
for the owner's automatic carousel to finish.

## Measured on 2026-12-25, one carousel running

- Server: 2 processors, load 0.3; 3.9 GB of memory, 1.4 GB available; disk 81% full.
- Worker: 320 MB in use, 696 MB at most since its restart, limit 1600 MB. No process was killed for lack of memory.

## Decisions

- At most two jobs at once, never two of the same company.
- Automatic carousels never take both places.
- The slide export keeps its lock of one: only one browser renders at a time.
- `GENERATION_WORKER_CONCURRENCY` stays the switch: 1 brings back today's behavior.

## Acceptance Criteria

- [x] WHILE a company's job runs WHEN another job of the same company is next THE worker SHALL pick another company's job.
- [x] WHILE an automatic carousel runs THE second place SHALL be free for work that a person approved.
- [x] WHEN two jobs run at once THE events, texts and images of one SHALL never reach the other.
- [x] BEFORE production changes, two real carousels SHALL run at once in a test setup with the production memory limits, and
      the worker SHALL stay under 1200 MB without provider rate-limit failures.
- [x] WHEN the setting is 1 THE worker SHALL behave as before.

## Dependencies

- Blocked-by: AE-0700

## Risks

- Model providers may limit two carousels at once; the limits are not known.
- State shared inside the worker process has only been used by one job at a time.

## Progress Log

### 2026-12-25

Ticket created. The owner's limit of one (ADR-0026) changes only with the owner's approval.

## Final Summary

Merged in #432 on 2026-12-25 (UTC) and live on production.
