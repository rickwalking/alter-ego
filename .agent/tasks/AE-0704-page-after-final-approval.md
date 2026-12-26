# AE-0704 — Show the way to the files after the final approval

Status: Dev Complete
Tier: T2
Priority: High
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: fix/ae-0704-show-the-files
Created: 2026-12-25
Updated: 2026-12-26

## Goal

After the final approval a company sees at once that its carousel is ready and where the files are.

## Problem

The page kept "Processing" and both buttons off after the final approval had finished. The "Open the files" button
appears only after a reload. After the reload the page tells a company to "release the carousel to the public site", which a
company cannot do.

## Scope

- The workspace page once a carousel is complete.

## Non-Goals

- The visual editor, which has its own ticket.

## Acceptance Criteria

- [x] WHEN the final approval ends THE page SHALL show the carousel as ready and the button to the files, without a reload.
- [x] WHERE publishing is off for the profile THE page SHALL speak of downloading, not of publishing.

## Gherkin Scenarios

See `frontend/tests/features/files-after-final-approval-ae0704.feature`.

## QA Checklist

- [ ] Gates of the touched side
- [ ] On production, with the test company

## Progress Log

- 2026-12-25: found while making a carousel for the test company on production; confirmed on screen.
- 2026-12-26: Implemented; dev summary added.
