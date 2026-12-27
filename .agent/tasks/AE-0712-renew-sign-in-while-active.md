# AE-0712 — Keep a person signed in while they work

Status: Done
Tier: T2
Priority: Medium
Type: Feature
Area: Backend, Frontend
Owner: Unassigned
Branch: feat/ae-0712-sign-in-renewal
Created: 2026-12-26
Updated: 2026-12-27

## Goal

Nobody is signed out in the middle of an edit.

## Problem

A sign-in ends 60 minutes after the password was entered, also while the person is using the slide editor.

## Scope

- The sign-in of the dashboard, for every company and the personal studio.

## Non-Goals

- Longer sign-ins for people who are not using the page.

## Acceptance Criteria

- [x] WHILE a person uses the dashboard THE sign-in SHALL be renewed before it ends.
- [x] WHEN 60 minutes pass without use THE sign-in SHALL end as it does today.
- [x] WHEN a set maximum time has passed since the password was entered THE sign-in SHALL end, also for an active person.
- [x] IF the password changed, the account was deactivated or the person signed out in that browser THEN no renewal SHALL be given. (A copied token still renews after a sign-out, until the 12 hours or a password change.)

## Gherkin Scenarios

- `backend/tests/features/sign_in_renewal_ae0712.feature`
- `frontend/tests/features/sign-in-renewal-ae0712.feature`

## QA Checklist

- [x] Gates of the touched side
- [x] Security review of the renewal

## Progress Log

- 2026-12-26: found while testing the slide editor on production. Waits for the owner's decision on the renewal and its
  maximum time; 12 hours is proposed.
- 2026-12-26: the owner approved the renewal, with 60 idle minutes and at most 12 hours.
- 2026-12-26: built and reviewed for security; two findings fixed. In review.

## Final Summary

Merged in #456 on 2026-12-26 (UTC) and live on production. Seen on production with a signed-in session: one renewal on the first click. The 60-minute and 12-hour limits are tested, not seen on production.
