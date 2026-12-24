# AE-0692 — Give each company its own logins

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0692-company-logins
Kanban Card: TBD
Created: 2026-12-24
Updated: 2026-12-24

## Goal

A company's own people sign in to the shared studio and see only their company.

## Problem

Only an administrator can open a company's studio, and an administrator also sees everything of the owner.

## Scope

- A user that belongs to one served company, chosen when the user is created.
- One gate that keeps every request of that user in the company.
- The dashboard, the user list and the create-user dialog.

## Non-Goals

- The studio's own web address (next change).
- Invitations by email, roles inside a company, or one person in two companies.
- Publishing for a company.

## Acceptance Criteria

- [x] An administrator creates a user for a served company; an unknown company and an administrator role are refused.
- [x] The user signs in to the company's create screen, with the company's name and pages.
- [x] The user cannot list, open or change anything of the owner or of another company, by any route.
- [x] A route that nobody opened to companies answers 403 to them.
- [x] A token without the company, or with another one, is refused.
- [x] When the company is no longer served, its users are refused and never see the owner's studio.
- [x] The owner's users, sessions and pages behave as before.
- [x] An independent security review found no way across companies.

## Gherkin Scenarios

`backend/tests/features/company_logins_ae0692.feature`, `frontend/tests/features/company-logins-ae0692.feature`

## Dependencies

- Related: AE-0685, ADR-0033, ADR-0034

## Progress Log

- 2026-12-24: requested by the owner. Built, with tests on both sides.
- 2026-12-24: an independent review found that an unusual sign-in header passed the gate, and five smaller leaks. All are
  closed and tested. Its second pass found no way across companies, and two small points that are closed too.

## Decision Log

- 2026-12-24: the company is in its own table, because production adds tables at startup but no columns.
- 2026-12-24: users of one company share its carousels; only the creator deletes one for good.

## QA Report

Security: two passes of an independent review, the second without a way across companies. Left as it is: the place in the
queue that a retry answers with counts the carousels of every company.

## Test Evidence

- `backend/tests/integration/test_company_logins_ae0692.py`
- `backend/tests/integration/test_company_isolation_ae0692.py`: the attacks of the review
- `frontend/src/middleware-company-member.test.ts`, `frontend/src/components/admin/user-company.test.tsx`
- Mutation: CI only.
