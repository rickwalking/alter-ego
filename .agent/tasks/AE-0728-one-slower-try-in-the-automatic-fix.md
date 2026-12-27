# AE-0728 — One try on the slower model in the automatic fix

Status: Done
Tier: T1
Priority: Medium
Type: Task
Area: Backend
Owner: Unassigned
Branch: fix/ae-0728-one-slower-try
Created: 2026-12-26
Updated: 2026-12-27

## Goal

The automatic fix of a slide ends sooner.

## Problem

A slide that no try fixes gets three tries on the fast model and two on the reasoning model, about 13 minutes. A try on the reasoning model takes three times as long (158 s against 53 s) and reaches the voice floor about as often (69% against 67%, see AE-0725).

## Scope

- One try on the reasoning model by default, for the personal studio and every company. The `AUTOPILOT_AUTOFIX_ESCALATION_ATTEMPTS` variable still changes it.

## Non-Goals

- The three fast tries, the models and the voice floor.

## Acceptance Criteria

- [x] WHEN the fast model did not fix a slide THE automatic fix SHALL try the reasoning model once.
- [x] WHEN the variable is set THE automatic fix SHALL use its value, and 0 SHALL turn the reasoning model off.

## Gherkin Scenarios

- `backend/tests/features/autofix_escalation_ae0407.feature`

## Progress Log

- 2026-12-26: approved by the owner. A few more slides will go to a person.
- 2026-12-26: built. Tests, gates and the Python 3.11 import pass; in review.

## Final Summary

Merged in #454 on 2026-12-26 (UTC) and live on production. On production the setting is 1. In the first automatic fix there every slide passed on a fast try, so the slower one was not needed.
