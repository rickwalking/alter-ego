# AE-0760 — Move the parts of a slide by hand

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0760-move-by-hand
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person puts any part of a slide where they want it, in every studio, and the files show it there.

## Problem

- The place of every text, point, label and drawing is fixed by the template.

## Scope

- A text, a whole point with its icon, box or label, the label above the title and the drawing of the company template can be moved.
- By dragging a handle, which snaps to the middle of the slide and to other texts; by the arrow keys on the handle; and by buttons beside the slide.
- A part goes back to its place with one button, and every move can be undone.
- A move counts for both languages.
- A moved text that leaves the slide or covers another text holds the slide. Whether it can be read is checked too.
- The template's own rules look at the slide without the moves.
- The message about too many points is listed under the points.

## Non-Goals

- New texts and points in a free place, and a colour for one icon or box: the next tickets.
- Moving the page number, the name of the studio or the closing line.
- Another place in each language.

## Acceptance Criteria

- [x] WHEN a person drags a text, a point, the label or the drawing THEN it SHALL stay there on the slide, in the preview and in the files.
- [x] WHEN a point is moved THEN its icon, box or label SHALL go along, also when its order in the list changes.
- [x] WHEN a part is near the middle of the slide or in line with another text THEN it SHALL snap to it.
- [x] WHEN a person cannot drag THEN arrow keys and buttons SHALL move the part as well.
- [x] WHEN a moved text leaves the slide, covers another text or cannot be read THEN the slide SHALL not be approved and the person SHALL be told.
- [x] WHEN a part goes back THEN the slide SHALL be the template's again.
- [x] WHEN nobody moved anything THEN pages and files SHALL stay as they were.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/move_parts_ae0760.feature`
- `frontend/tests/features/move-parts-ae0760.feature`

## Implementation Plan

- Keep the moves in the look of the slide and draw them as a stylesheet of their own, which the checks of a template switch off.

## Progress Log

- 2026-12-28: built and tried in a real browser in both studios.
