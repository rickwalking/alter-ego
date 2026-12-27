# AE-0748 — A password the browser filled in signs in

Status: Review
Tier: T1
Priority: Critical
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: fix/ae-0748-autofilled-sign-in
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A password form sends what its fields show.

## Problem

A browser that filled in the email and the password before React ran gave no change event. The form sent two empty texts, the server refused them, and the page called the password wrong. The form for a new password had the same fault. The dialogs for users open after a click, so they do not.

## Scope

- The sign-in form and the form for a new password keep their own values and are read when they are sent.
- A request the server cannot read (422) asks for the fields again. It is not called a wrong password.

## Acceptance Criteria

- [x] WHEN the browser filled the fields before the page was ready THEN the sign-in SHALL send what they show.
- [x] WHEN a sign-in is refused THEN the fields SHALL keep what they held.
- [x] WHEN the server cannot read the fields THEN the page SHALL not call them wrong.
- [x] WHEN the browser filled the current password THEN the change of password SHALL send it.
- [x] Seen on the live site.

## Gherkin Scenarios

- `frontend/tests/features/autofilled-sign-in-ae0748.feature`

## Progress Log

- 2026-12-27: reproduced with a page that is filled before React takes it over; the test fails on the old code.
