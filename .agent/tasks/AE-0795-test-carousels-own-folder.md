# AE-0795 — Every test carousel has its own folder

Status: In Development
Tier: T1
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0795-publish-conflict
Created: 2026-12-29
Updated: 2026-12-29

## Goal

Publishing in a test never answers 409 because another test file is writing its own carousel.

## Problem

- On main, one set-up share of the mutation job failed: the first publish of a fresh carousel answered 409.
- The share runs its test files beside each other in several processes. The test helpers wrote every carousel's files to
  one fixed folder in `/tmp`, so a publish could check a picture that another process had just opened for writing.
- Rewriting that folder from a second process on purpose made 5 of 12 publishes answer 409, naming a broken picture.
- The log of the failed run does not hold the text of the 409, so this is the most likely cause, not a proven one.

## Scope

- Each test carousel gets a folder of its own under one temporary folder, removed when the run ends.
- A test that half-written files of another carousel do not stop a publish, and that a carousel's own do.

## Non-Goals

- Product code. No public/user-visible behavior change: only files under `backend/tests` change, so there is no
  `.feature` file.
- The one database connection that all sessions of these tests share, the background workers' included. Production gives
  each session its own.

## Acceptance Criteria

- [x] WHEN another carousel's files are half written THEN a publish SHALL answer 200.
- [x] WHEN the carousel's own files are half written THEN a publish SHALL answer 409.
- [x] WHEN the shared folder is put back THEN the new test SHALL fail.

## Decision Log

- 2026-12-29: the live site is not affected. Each carousel has its own folder there, and a finished version is moved into
  place whole. A publish can still answer 409 while the same carousel is being changed, which is what the check is for.

## Test Evidence

See `.agent/reports/AE-0795.dev-summary.md`. Affected gates: format, lint, comments, gherkin-refs.
