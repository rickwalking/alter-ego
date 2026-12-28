# AE-0762 — Add texts and bullets anywhere on a slide

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0762-add-texts
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person puts texts of their own on any slide, in every studio, and the files show them there.

## Problem

- A slide only takes the texts its template asks for. A note, a call or one more bullet has no place.

## Scope

- Up to six added texts on every slide, also the first and the last one, each plain or as a bullet with an icon.
- A new text starts at a free place and can be dragged anywhere. It has the size, font, colour, weight and style of any other text.
- Another icon, no icon, delete, undo and older versions work as they do for points.
- The text is written in both languages. An empty one holds the slide.
- The checks for wording, claims and voice read added texts like the others.
- An added text that leaves the slide, covers another text or cannot be read holds the slide.
- Moved and added texts are compared by their letters, so a title may come close to the number above it.

## Non-Goals

- The closing line of a company and a colour for one icon or box: the next ticket.
- Writing the English text by itself.
- Added texts in the blog post or the caption.

## Acceptance Criteria

- [x] WHEN a person adds a text or a bullet THEN it SHALL show where it lies, in the preview and in the files of both studios.
- [x] WHEN a text is added THEN it SHALL start where nothing else is written, if there is such a place.
- [x] WHEN the last added text is deleted or undone THEN nothing of it SHALL be left on the slide.
- [x] WHEN an added text is empty in one language THEN the slide SHALL not be approved and the text SHALL be named.
- [x] WHEN an added text breaks a rule for wording or covers another text THEN the person SHALL be told.
- [x] WHEN nobody added anything THEN pages and files SHALL stay as they were.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/added_texts_ae0762.feature`
- `frontend/tests/features/added-texts-ae0762.feature`

## Implementation Plan

- Keep the added texts as one more list of the slide, and their places among its moves, so that saving, undo, versions and checks take them along.

## Progress Log

- 2026-12-28: built and tried in a real browser in both studios.
