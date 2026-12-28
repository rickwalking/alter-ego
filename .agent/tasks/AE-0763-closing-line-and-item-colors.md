# AE-0763 — Change the closing line, and colour one icon or box

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0763-closing-line
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person can write another closing line for one carousel, and colour one icon or one box of a slide, in every studio.

## Problem

- The last slide always says the studio's sentence. The editor shows it but does not let anyone change it.
- A colour for icons or boxes changes all of them on a slide.
- The eye icon is drawn wrong, and a new text can start on a drawing, on a photo or exactly on another new text.

## Scope

- The closing line is a text like the others: words, size, font, colour, place, in both languages. Only a changed one is stored.
- One point has its own colour for its icon or number and for its box, label or box to tick. An added text can get a box under it.
- The checks for wording, claims, voice and readability cover both.
- The eye icon, and the place where a new text starts.

## Non-Goals

- Changing the studio's own sentence for every carousel.
- Writing the English closing line by itself.

## Acceptance Criteria

- [x] WHEN a person writes another closing line THEN the preview and the files of both studios SHALL show it, only in the language it was written in.
- [x] WHEN nobody changed the closing line THEN nothing of it SHALL be stored and pages and files SHALL stay as they were.
- [x] WHEN work was saved before this change THEN it SHALL still open.
- [x] WHEN the closing line is empty in a language THEN the slide SHALL be held and the line named.
- [x] WHEN one point gets a colour THEN only that point SHALL have it, also when it is moved in the list.
- [x] WHEN a point of the company template gets a colour THEN what is written on it SHALL be readable and the files SHALL be made.
- [x] WHEN a new text is added THEN it SHALL not start on a drawing or a photo while there is room, nor exactly on another new text.
- [x] The eye icon is drawn whole.
- [x] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/closing_line_ae0763.feature`
- `backend/tests/features/item_colors_ae0763.feature`
- `frontend/tests/features/closing-line-ae0763.feature`
- `frontend/tests/features/item-colors-ae0763.feature`
- `frontend/tests/features/added-texts-ae0762.feature`

## Implementation Plan

- Offer the studio's sentence as a text of the last slide and store it with the slide only when it differs.
- Keep the colours of an item in the look of the slide, by the same names as its moves.

## Progress Log

- 2026-12-28: built and tried in a real browser in both studios.
- 2026-12-28: the independent test found four faults, all fixed: the box of an added text could hide another text; a moved
  point of the paper template jumped in the live preview; an emoji passed in the closing line; a new text could start on the
  edge of a card.
