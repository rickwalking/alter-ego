# AE-0712 — Keep a person signed in while they work

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Backend, Frontend
Owner: Unassigned
Branch: TBD
Created: 2026-12-26
Updated: 2026-12-26

## Goal

Nobody is signed out in the middle of an edit.

## Problem

A sign-in ends 60 minutes after the password was entered, also while the person is using the slide editor.

## Scope

- The sign-in of the dashboard, for every company and the personal studio.

## Non-Goals

- Longer sign-ins for people who are not using the page.

## Acceptance Criteria

- [ ] WHILE a person uses the dashboard THE sign-in SHALL be renewed before it ends.
- [ ] WHEN 60 minutes pass without use THE sign-in SHALL end as it does today.
- [ ] WHEN a set maximum time has passed since the password was entered THE sign-in SHALL end, also for an active person.
- [ ] IF the password changed, the account was deactivated or the person signed out elsewhere THEN no renewal SHALL be given.

## Gherkin Scenarios

To be written before the code, one per criterion.

## QA Checklist

- [ ] Gates of the touched side
- [ ] Security review of the renewal

## Progress Log

- 2026-12-26: found while testing the slide editor on production. Waits for the owner's decision on the renewal and its
  maximum time; 12 hours is proposed.
