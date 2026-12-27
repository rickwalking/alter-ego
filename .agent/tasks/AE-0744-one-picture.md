# AE-0744 — A wish for one picture changes that picture only

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0744-one-picture
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person who asks for another picture on one slide gets that one, and keeps the others.

## Problem

- "Only slide 7: a person throwing a file away. The other pictures are great" drew all seven pictures again, each with that person. The good ones were overwritten.
- The wish is added to the visual direction of the whole carousel, which goes into every prompt.
- "Do not touch slides 2, 3 and 4" was read as a list of slides to change, for texts as well.

## Scope

- A wish that names slides goes into the prompts of those slides. The others keep their prompt, so their picture is used again.
- Slides that a note wants left alone are not changed, in pictures and in texts.
- The picture that is replaced stays among the files.

## Non-Goals

- A button to bring an earlier picture back, and a wish from inside the editor.
- Carousels whose visual direction already holds an earlier wish.

## Acceptance Criteria

- [x] WHEN a wish names a slide THEN only its picture SHALL be drawn again.
- [x] WHEN a wish names no slide THEN all pictures SHALL be drawn again, as before.
- [x] WHEN a note names slides to leave alone THEN their pictures and texts SHALL stay.
- [x] WHEN a picture is replaced THEN the earlier one SHALL be kept.
- [ ] Seen on the live site: one picture changed and the others the same files.

## Gherkin Scenarios

- `backend/tests/features/one_picture_ae0744.feature`

## Progress Log

- 2026-12-27: reproduced from a live report, fixed and tested with a whole carousel drawn by a stand-in.
