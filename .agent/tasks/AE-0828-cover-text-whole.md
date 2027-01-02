# AE-0828 — The small text of a cover never ends inside a sentence

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Backend
Owner: Unassigned
Branch: fix/ae-0828-cover-text-whole
Created: 2027-01-02
Updated: 2027-01-02

## Goal

The small text of a cover is a whole short sentence or phrase, or it is left out, in both languages.

## Problem

A cover said "O Copilot escreve uma função em 10…". The repair that runs when the review is built kept the words that fit
the limit (40 characters) and added "…". It did so because the step before it, which asks a model for a shorter text, had
stopped at the first answer it could not read: a list, words before the JSON or a broken answer raised a TypeError, and
there was no second attempt. A second place cut drafts at a word, without "…", before that step could see them. Slides
inside the carousel went through the same two places.

## Scope

- No automatic step cuts a text inside a sentence. Whole sentences that fit are kept.
- A cover text that still does not fit is left out in both languages.
- An answer of the shorten step is read when it is a list, one object or has words around it. One that cannot be read uses
  up one of the two attempts there already were.
- The limit of a cover text follows what the designs hold.
- A text a person wrote is not shortened when the content step runs again, nor by the repair a person starts.

## Non-Goals

- The drawings of the designs.
- Earlier versions of the contracts. Carousels on the current ones get the new limits too, which only grew.
- Research and the choice of sources (AE-0829).

## Acceptance Criteria

- [x] WHEN a text is over its limit THEN no automatic step SHALL end it inside a sentence or add "…".
- [x] WHEN whole sentences of a text fit THEN they SHALL be kept.
- [x] WHEN no sentence of a cover text fits in one language THEN both languages SHALL be left out.
- [x] WHEN no sentence of another slide's text fits THEN the text SHALL stay whole and be reported as too long.
- [x] WHEN a cover of a new carousel has no small text THEN it SHALL pass the check and be drawn in every design.
- [x] WHEN an answer of the shorten step cannot be read THEN the step SHALL ask again within the attempts it already had.
- [x] WHEN a person wrote a text THEN no automatic step SHALL shorten it.
- [x] WHEN a cover text is at its limit THEN every design SHALL draw it whole.

## Gherkin Scenarios

- `backend/tests/features/cover_text_whole_ae0828.feature`

## Implementation Plan

- `whole_sentences.py`, `cover_text.py` and `fix_answers.py`; the cut is removed from the repair and from the cleaning of
  drafts.
- No migration, no new prompt, no change to a released prompt.

## Decision Log

- 2027-01-02: measured at 32 px on 1080 x 1350. The built-in cover with a person holds 53 to 59 characters of common text
  on a line, so its limit is 52 on one line. The built-in cover of the other modes holds 57 to 64 on a line and has room
  for two, so its limit is 90 on two lines. The six families hold 180.
- 2027-01-02: a cover without small text is complete, so the contracts of new carousels no longer block it.
- 2027-01-02: the limits are changed in the contracts of today, not in new versions, so a carousel in progress gets them
  too. The recorded personal prompts and pages are the same; only the recorded sums of the five contracts differ.
- 2027-01-02: a text of a slide inside the carousel is its content. It is reported, never left out.

## Progress Log

- 2027-01-02: cause found, scenarios and tests written, built, pictures drawn.

## Files Touched

See the pull request.

## Test Evidence

- `backend/tests/unit/application/test_whole_sentences_ae0828.py`
- `backend/tests/unit/application/test_fix_answers_ae0828.py`
- `backend/tests/unit/application/test_cover_text_whole_ae0828.py`
- `backend/tests/integration/test_cover_text_whole_ae0828.py`
