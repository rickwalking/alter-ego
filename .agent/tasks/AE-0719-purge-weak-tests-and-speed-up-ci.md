# AE-0719 — Purge weak tests and make CI faster

Status: Done
Tier: T2
Priority: High
Type: Refactor
Area: Backend, Frontend, CI
Owner: Unassigned
Branch: test/ae-0719-test-purge
Created: 2026-12-26
Updated: 2026-12-27

## Goal

A pull request gets its verdict in a fraction of the time, red means something is wrong, and every test left can fail for a reason that matters.

## Problem

- CI took about an hour for a backend change. Every gate ran twice per pull request, the slow runs were serial, and mutation waited for the tests.
- 23 of the 29 red runs of the last 30 days had no good reason.
- Some tests cannot fail, repeat what the types prove, test a library, or check that a removed feature is still gone.

## Scope

- Judge every test of both sides; delete or trim the weak ones, together with their obsolete Gherkin scenarios.
- List the tests that caught real mistakes, and keep all of them.
- Run each gate once per pull request, and split the backend tests, the backend mutation run and the frontend tests.
- Fix the causes of the flaky tests found in ten full runs.

## Non-Goals

- Product code, `deploy.yml`, thresholds, and which checks block a merge.

## No `.feature` file (AE-0153)

- No public or user-visible behavior changes: only tests, CI workflows and CI scripts.
- Seeded violations: `test_split_runs_ae0719.py` (a missing part, a part counted twice, a low score and an unknown part all fail) and `test_ci_gate_parts_ae0698.py` (every gate runs, and a failed part turns the documented check red).
- Affected gates: `backend:test`, `backend:diff-cover`, `backend:mutation`, `frontend:test`.

## Acceptance Criteria

- [x] THE pull request SHALL run every gate of `gates.sh` exactly once.
- [x] IF a part of a split run fails or is missing THEN the documented check SHALL fail.
- [x] THE thresholds and the blocking checks SHALL not change.
- [x] THE tests listed in `docs/guides/good-tests.md` SHALL all still exist.
- [x] WHEN a test is deleted for an obsolete scenario THE scenario SHALL be deleted with it.

## QA Checklist

- [x] Gates of both sides
- [x] Mutation in CI
- [x] CI time before and after

## Progress Log

- 2026-12-26: judged 12,535 tests; split CI; deleted 278 and trimmed 23. CI from 77 to 21 minutes.

## Final Summary

Merged in #447 on 2026-12-26 (UTC) and live on production.
