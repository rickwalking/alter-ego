# AE-0714 — Refuse text nobody can store, hide other companies' ids, and keep worker connections

Status: Done
Tier: T2
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0714-server-bugs
Created: 2026-12-26
Updated: 2026-12-27

## Goal

The three server problems found by the adversarial test of the studio are gone.

## Problem

- Half an emoji or a null character in a request gave a 500.
- A company's user could tell another company's carousel id from an unknown one by the status code. No content leaked.
- A worker that makes one carousel at a time ran out of database connections when ten carousels had the autopilot on, and
  one step failed. Production makes two at a time and did not show it in one run.

## Scope

- The API's input, the carousel access checks for a company's users, and the size of the worker's connection pool.

## Non-Goals

- Shorter transactions in the autopilot's checks.

## Acceptance Criteria

- [x] IF a path, query or JSON body has text that cannot be stored THEN THE API SHALL answer 422 with a code.
- [x] WHEN a company's user asks about another company's carousel THE answer SHALL be that of an unknown id.
- [x] THE worker's pool SHALL have a share for the work beside the carousels.

## Gherkin Scenarios

- `backend/tests/features/server_answers_ae0714.feature`

## QA Checklist

- [x] Gates of the touched side
- [x] Ten carousels with the autopilot on and one place in the worker, on the local test copy

## Progress Log

- 2026-12-26: found by the adversarial test on a local copy; each one reproduced before it was fixed, except the
  connections, where the pool's arithmetic explains the failure.

## Final Summary

Merged in #442 on 2026-12-26 (UTC) and live on production.
