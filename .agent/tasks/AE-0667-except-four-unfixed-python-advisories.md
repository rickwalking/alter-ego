# AE-0667 — Except four Python advisories that have no fixed release

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Claude
Branch: fix/ae-0667-pip-audit-exceptions
Created: 2026-12-22
Updated: 2026-12-22

## Goal

`backend:pip-audit` passes again without hiding any other advisory.

## Problem

Advisories published on 2026-12-22 fail the audit on every backend pull request. The newest releases are affected too, so no upgrade clears them:
- orjson (3.13.0 is the newest): PYSEC-2026-4403, PYSEC-2026-4405, PYSEC-2026-4406.
- pillow (13.0.0 is the newest): CVE-2026-137940.

## Scope

- Except exactly these four ids in the audit gate. The owner approved the exception on 2026-12-22.

## Non-Goals

- Excepting a package, or any other advisory.

## Acceptance Criteria

- [x] WHEN only the four advisories are present THE gate SHALL pass.
- [x] WHEN any other advisory is present THE gate SHALL fail.
- [ ] WHEN orjson or pillow ships a fix THE matching ids SHALL be removed and the package upgraded.

## Repro Steps

1. On `main`, run `bash scripts/ci/gates.sh backend:pip-audit`.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-22

Exception added. No public or user-visible behavior change, so no `.feature` file; the gate test seeds an advisory outside the list and checks that it fails.

## Files Touched

- `scripts/ci/gates.sh`
- `backend/tests/unit/scripts_ci/test_pip_audit_exceptions.py`

## Test Evidence

- `backend:pip-audit`: PASS against the real advisory database.
- `test_pip_audit_exceptions.py`: 5 passed.

## QA Report

Pending.

## Blockers

None.
