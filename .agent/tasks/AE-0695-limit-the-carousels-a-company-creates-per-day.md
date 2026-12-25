# AE-0695 — Limit the carousels a company creates per day

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0695-company-daily-limit
Kanban Card: TBD
Created: 2026-12-25
Updated: 2026-12-25

## Goal

A company's users create at most a set number of carousels a day.

## Problem

Their carousels are generated with the deployment owner's paid model accounts, and nothing limits how many they create.

## Scope

- One daily number per company, shared by its users, set by `COMPANY_DAILY_CAROUSEL_LIMIT` (5 unless set).
- The create screen says why the next one is refused.

## Non-Goals

- A different number for each company, and showing how many are left.
- Limiting the revisions of one carousel, which have their own cap.

## Acceptance Criteria

- [x] The company's users share the daily number, and the next carousel is refused and not stored.
- [x] Deleting a carousel does not give its place back, and a refused request takes none.
- [x] The number starts again at midnight in Sao Paulo.
- [x] Administrators and the owner's studio are not limited.
- [x] Two requests at once cannot both take the last place.
- [x] The create screen explains the refusal in Portuguese and English.

## Gherkin Scenarios

`backend/tests/features/company_daily_limit_ae0695.feature`

## Dependencies

- Related: AE-0692, ADR-0034

## Progress Log

- 2026-12-25: requested by the owner and built.

## Decision Log

- 2026-12-25: the number is in its own table, so deleting a carousel does not give its place back.
- 2026-12-25: only creating counts. Starting a carousel again returns its existing state, and a start that failed may be
  repeated without a new place.

## QA Report

`.agent/reports/AE-0695.qa.md`: PASS, once the checks of the pull request are green.

## Test Evidence

- `backend/tests/integration/test_company_daily_limit_ae0695.py`
- `frontend/src/app/dashboard/create/create-error-message.test.ts`
- Mutation: CI only.
