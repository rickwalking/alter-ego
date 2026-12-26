# AE-0720 — Keep the warning about a law without a source, and log each attempt of the automatic fix

Status: In Development
Tier: T2
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0720-law-warning
Created: 2026-12-26
Updated: 2026-12-26

## Goal

A person who edits an insurer's carousel is told when a slide says what the law says and names no source, at every step.

## Problem

- The content step warns about it. The editor never ran that check, and finishing, repairing or automatically fixing the slides made a new report without the claim rules. The warning was gone at the final review.
- An automatic fix of five slides took 14 minutes and left one slide with a low voice score. The log does not say what each attempt did, so the cause is unknown.

## Scope

- The claim rules in every report made after the content step.
- One log line for each attempt of the automatic fix.

## Non-Goals

- Holding a slide for this warning. A person decides on it.
- Changing how the automatic fix works. The log comes first.

## Acceptance Criteria

- [x] WHEN a slide is changed to say what the law says and names no source THE editor SHALL show a warning that does not hold the slide.
- [x] WHERE a studio has no claim rules THE editor SHALL not show it.
- [x] WHEN the slides are finished, repaired or automatically fixed THE new report SHALL have the claim rules' findings.
- [x] WHEN the automatic fix tried a slide THE log SHALL have the checks before and after, the voice score, the refused checks and the seconds of each attempt.

## Gherkin Scenarios

- `backend/tests/features/law_warning_stays_ae0720.feature`

## QA Checklist

- [ ] Backend gates
- [ ] After the deploy: read the log of one automatic fix

## Progress Log

- 2026-12-26: written on top of AE-0718.
