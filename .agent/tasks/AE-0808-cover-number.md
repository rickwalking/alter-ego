# AE-0808 — The number on the cover is the number the carousel shows

Status: Dev Complete
Tier: T1
Priority: Medium
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0808-cover-number
Created: 2026-12-30
Updated: 2026-12-30

## Goal

When the cover or the last slide promises a number of items ("6 ajustes", "Quatro hábitos"), the carousel shows that many,
or the number is corrected before a person reviews it, in both languages.

## Problem

- A list holds four points at most, and the writer joins facts to fit. The cover keeps the number of the topic.
- `points_count_false` compares a number only with the list on its own slide, and never reads the cover.
- Measured on 176 stored carousels: 14 promise a number of items there, 4 of them a false one (12 texts, both languages).
  All four have the items in one list of three or four points. Six carousels promise one item on each slide, and none of
  those is false.

## Scope

- A deck check: the number is false when no list has that size, there are fewer content slides, no title numbers its item
  that far ("quinto erro") and the sentence does not name the items itself.
- The true number is the list that counts the same thing, or the list right after the cover, or the content slides.
- Settled by code in the fresh drafts, before the translation, and again in the gate repair and the autofix. The same
  number in the other language follows.
- What a person writes later is named by a warning, `announced_count_false`. It never holds a slide.

## Non-Goals

- Making the planner spread six items over six slides. It needs new versions of the released prompt packs.
- The caption and the posts.

## Acceptance Criteria

- [x] WHEN the cover promises another number than the carousel shows THEN the drafts SHALL say the true one, before the
      translation.
- [x] WHEN the last slide repeats that number THEN it SHALL be corrected too.
- [x] WHEN the number is a price, year, percentage, deadline, share, a number tied to a name, or a fact the slides report
      THEN it SHALL stay.
- [x] WHEN a finished text is false in one language THEN both SHALL be corrected together.
- [x] WHEN the points of a list are not there yet, or only some slides are given THEN nothing SHALL be judged.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/cover_number_ae0808.feature`

## Decision Log

- 2026-12-30: a warning and not a blocker. Which content slide shows an item cannot be known, so a cover that says less than
  the slides show ("4 fatos" over five slides) is left alone.
- 2026-12-30: no correction in the plan. Of 180 stored plans one had a false number, and the drafts correct that one. In
  the plan of the "6 ajustes" carousel the list still has six points: the number becomes false when the points are written.
- 2026-12-30: a cover that counts changes, rules, risks or stages is left alone. It may report a fact.
- 2026-12-30: an opening the person picked is corrected too when it is false. They see it in the review.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/announced_count.py`
- `backend/src/rag_backend/domain/promised_count.py`
- `backend/src/rag_backend/application/services/carousel/`: the writer, the gate repair, the autofix and the deck rules
- `frontend/src/modules/editorial/workspace/constants.ts`, `frontend/src/i18n/locales/`
- `docs/backend/slide-copy-validators.md`

## Test Evidence

See `.agent/reports/AE-0808.dev-summary.md`.
