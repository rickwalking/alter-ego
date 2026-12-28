# AE-0759 — Add, move and delete the points of a slide

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0759-list-points
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person changes the points of a slide's list in the editor: adds one, puts them in another order, deletes one, and chooses the icon of each.

## Problem

- The editor writes only texts that already have a place. A point cannot be added, moved or deleted.
- A summary with missing points holds the approval, and nobody can repair it by hand.
- The icon of a point is the one the writers chose.

## Scope

- Add a point, up to as many as the slide shows; move it up or down; delete it. Both languages keep the same points.
- The words, sizes and styles of a point go along when it moves.
- An icon for each point, from the ten the writers know and 54 more, where the slide shows icons.
- A handwritten label, where the template draws one beside each point, belongs to its point: it goes along, can be written, and a new point has none.
- A point without a text, or written in one language only, holds the slide and is named.
- Undo, versions, autosave and "someone else saved first" work with points too.

## Non-Goals

- Moving a text or an icon freely over the slide, and new texts or bullets outside a list; that is the next ticket.
- Points on a slide whose layout has no list.
- Another layout for four points: carousels that have four are drawn as before.
- The writers do not get the new icons.

## Acceptance Criteria

- [x] WHEN a person adds a point THEN it SHALL be there in both languages with an icon, and its text SHALL be open to be written.
- [x] WHEN a point moves THEN its words, sizes, styles and icon SHALL go along in both languages.
- [x] WHEN a point is deleted THEN one undo SHALL bring it back as it was.
- [x] WHEN a person chooses an icon THEN only that point SHALL have it, on the slide and in the files.
- [x] WHEN a point has no text in a language THEN the slide SHALL not be approved and the person SHALL be told where.
- [x] WHEN a summary has too few points THEN a person SHALL be able to add them.
- [x] WHEN texts are published THEN points SHALL not be added, moved or deleted.
- [x] WHEN nobody changed the points THEN slides, drafts, versions and files SHALL stay as they were.
- [x] WHEN a point with a handwritten label moves, goes or comes back THEN its label SHALL stay beside it in both languages, and a new point SHALL not get a number between words.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/slide_points_ae0759.feature`
- `frontend/tests/features/slide-points-ae0759.feature`

## Progress Log

- 2026-12-28: built and looked at in a real browser in both studios.
- 2026-12-28: a test found the handwritten labels of a company stayed at their place when the points moved; a label is now a text of its point.
