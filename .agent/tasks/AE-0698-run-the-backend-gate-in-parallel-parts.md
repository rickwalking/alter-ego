# AE-0698 — Run the backend gate in parallel parts

Status: Dev Complete
Tier: T1
Priority: High
Type: Chore
Area: Infra
Owner: Unassigned
Branch: ci/ae-0698-parallel-backend-gate
Created: 2026-12-25
Updated: 2026-12-25

## Goal

The required backend gate finishes well inside its 90 minutes, and still runs every check.

## Problem

`backend-gate` ran the tests and then the mutation tests in one job. On 2026-12-25 the tests took 52 minutes on a slow
runner, and GitHub stopped the job at 90 minutes with the mutation tests half done. No check had failed, but the pull
request could not merge.

## Scope

- `ci-gate.yml`: `backend-gate` runs as two jobs at the same time: `checks` (every gate but mutation) and `mutation`.
- `gates.sh`: `--except=<gate>` leaves one gate out and reports it as SKIP; `--list` prints the gates and runs nothing.

## Non-Goals

- The mutation threshold, the 90-minute limit and the list of gates stay as they are.
- Making the tests themselves faster.

## Acceptance Criteria

- [x] WHEN a pull request changes the backend THE two parts together SHALL run every backend gate exactly once.
- [x] IF one part fails or is cancelled THEN `ci-gate` SHALL fail.
- [x] WHEN a gate is left out of a run THE summary SHALL report it as SKIP, never as PASS.
- [x] IF the name of the gate to leave out is unknown THEN `gates.sh` SHALL stop with an error.

## Classification (no `.feature`, AE-0153 CI/tooling path)

- No public or user-visible behavior changes.
- Seeded violation: with the `mutation` part removed from the workflow,
  `test_the_parts_cover_every_backend_gate_once` fails.
- Affected gates: `backend-gate` and `ci-gate`.

## Affected Areas

- CI workflow, gate script

## Dependencies

- Related: AE-0203, AE-0417, AE-0448

## Progress Log

### 2026-12-25

Ticket created and implemented.

## Files Touched

- `.github/workflows/ci-gate.yml`
- `scripts/ci/gates.sh`
- `backend/tests/unit/scripts_ci/test_ci_gate_parts_ae0698.py`

## Test Evidence

See `.agent/reports/AE-0698.dev-summary.md`.

## QA Report

Pending: the two parts must pass on this pull request.

## Blockers

None.
