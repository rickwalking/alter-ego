# AE-0697 — Give the studio an address of its own

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0697-studio-address
Kanban Card: TBD
Created: 2026-12-25
Updated: 2026-12-25

## Goal

Companies sign in at a neutral address, without passing through the owner's site.

## Problem

A company's user signs in on the owner's personal site, with the owner's name and theme on the page.

## Scope

- `STUDIO_HOST`, the host name of the studio. Empty means nothing changes.
- On that address: sign-in, password and the company's studio, with neutral looks, and nothing of the owner's site.

## Non-Goals

- Choosing or buying the domain, its DNS and its certificate.
- One address per company.
- Moving the owner's own dashboard.

## Acceptance Criteria

- [x] On the studio address a visitor sees a neutral sign-in, and none of the owner's pages or files.
- [x] A company's user works in their company's studio there.
- [x] Anyone else signed in is refused there, and can sign in as another user.
- [x] Search engines are told to read nothing there.
- [x] The owner's address, and an installation without the setting, answer as before.

## Gherkin Scenarios

`frontend/tests/features/studio-address-ae0697.feature`

## Dependencies

- Related: AE-0692, AE-0695, ADR-0034

## Progress Log

- 2026-12-25: requested by the owner and built. The domain is still to be chosen.

## Decision Log

- 2026-12-25: the address decides only what is shown. Who reaches what is decided by the user, as before.

## QA Report

`.agent/reports/AE-0697.qa.md`: PASS, once the checks of the pull request are green.

## Test Evidence

- `frontend/src/middleware-studio-host.test.ts`, `frontend/src/lib/studio-company.test.ts`
- Mutation: CI only.
