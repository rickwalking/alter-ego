# AE-0727 — The reviewer judges what a slide draws

Status: Done
Tier: T1
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0727-review-what-is-drawn
Created: 2026-12-26
Updated: 2026-12-27

## Goal

A company's approval is held only for words a reader sees.

## Problem

The scores of the final review read every saved text of a slide. The company's template draws the heading, one paragraph, up to four points and the labels, and on the last slide its own sentence in place of the saved copy. A text the editor marks as not shown could lower a score, and the person had nothing on the slide to correct.

## Scope

- The text the reviewer gets for the final approval, and so the text whose change asks for new scores.

## Non-Goals

- The checks of the law's rules: they still read every saved text.
- The scores of the drafts in the content step.

## Acceptance Criteria

- [x] WHEN a company's carousel is scored for its approval THE reviewer SHALL get the words the template draws, and no other.
- [x] WHEN only a text that is not drawn changes THE scores SHALL still count.
- [x] WHERE a template does not tell what it draws THE reviewer SHALL get every saved text.

## Gherkin Scenarios

- `backend/tests/features/review_what_is_drawn_ae0727.feature`

## Progress Log

- 2026-12-26: found in a live test of the final review.
- 2026-12-26: built. Tests, gates and the Python 3.11 import pass; in review.

## Final Summary

Merged in #455 on 2026-12-26 (UTC) and live on production. Not yet seen on production.
