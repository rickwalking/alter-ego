# AE-0715 — Show the handwritten labels in the review, and problems without codes

Status: Done
Tier: T2
Priority: Low
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0715-review-labels
Created: 2026-12-26
Updated: 2026-12-27

## Goal

A company reads every word of a slide before approving it, and reads problems in plain words.

## Problem

Three findings of the browser testers on a company's studio:

- The review does not show the small labels written by hand inside a drawing, although the final score reads them.
- A problem on a slide ends with its internal code.
- The top bar of the dashboard is see-through, so the page shows behind its text while scrolling.

## Scope

- The labels a slide draws, in the content and final reviews.
- The problem lists of the content review and of the design recovery.
- The company theme's top bar.

## Non-Goals

- Editing the labels.
- Any change to the drawn slides or to the personal studio.

## Acceptance Criteria

- [x] THE review SHALL list the handwritten labels that the slide draws, in both languages.
- [x] IF a label is not drawn THEN the review SHALL not list it.
- [x] WHERE the studio is a company's THE problem lists SHALL not show internal codes.
- [x] WHERE the studio is a company's THE top bar SHALL be solid.

## Gherkin Scenarios

- `backend/tests/features/review_labels_ae0715.feature`
- `frontend/tests/features/review-labels-ae0715.feature`

## QA Checklist

- [x] Gates of the touched sides
- [x] In the testers' browser

## Progress Log

- 2026-12-26: the review and the page now ask the same function which labels a slide draws.

## Final Summary

Merged in #444 on 2026-12-26 (UTC) and live on production.
