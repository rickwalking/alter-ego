# AE-0747 — Only the pictures a person asked for are drawn again

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0747-picture-scope
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A wish for one picture changes that picture and no other.

## Problem

- "no 3 kero um cadeado grande, e no slide cinco umas moedas" named no slide the patterns knew. The wish went to all slides and seven pictures were drawn again. The patterns misread 23 of 35 ways to name a slide.
- Whether a picture is drawn was decided by its prompt alone. An old wish that stood in the general direction steered every later drawing.
- The page counted slides as pictures: it told of 9 where 7 were drawn.

## Scope

- The form for other pictures has a tick for each slide that has one. Nothing is sent without a tick.
- Without ticks (messages, API) the fast model reads which slides are meant and what each one shows. When it fails, the slide numbers count. When no slide is understood nothing is drawn and the person is asked.
- Each decision opens a round with its slides. A listed slide is drawn once; every other slide keeps its file, whatever its prompt says now.
- A sentence of the general direction that is about one slide moves to that slide.
- The designer tells what changed.

## Non-Goals

- Other pictures from inside the editor, and choosing the style there: a later ticket.
- Not counting a round when the designer only asks back.

## Acceptance Criteria

- [x] WHEN a person ticks slides THEN only their pictures SHALL be drawn again.
- [x] WHEN a wish has no ticks THEN every picture SHALL be drawn only if the person speaks of all of them.
- [x] WHEN no slide is understood THEN nothing SHALL be drawn and the person SHALL be asked.
- [x] WHEN the words ask for a slide without a tick THEN nothing SHALL be drawn and the person SHALL be asked.
- [x] WHEN slides have a tick THEN the page SHALL say that only these will be made again.
- [x] WHEN a round breaks or is approved THEN pictures it already drew SHALL not be drawn again.
- [x] WHEN a person returns to an earlier wording THEN the picture SHALL be drawn again.
- [x] WHEN a round ends THEN the page SHALL name the slides that changed.
- [x] Seen on the live site: two slides of seven changed.

## Gherkin Scenarios

- `backend/tests/features/picture_scope_ae0747.feature`
- `backend/tests/features/one_picture_ae0744.feature`
- `frontend/tests/features/picture-scope-ae0747.feature`
- `frontend/tests/features/slides-step-ae0742.feature`

## Progress Log

- 2026-12-27: built the round, the reader of wishes, the ticks and the designer's answer.
