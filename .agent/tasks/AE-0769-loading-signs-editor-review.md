# AE-0769 — Loading signs in the slide editor and on the review page

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0769-loading-signs-editor
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Whoever edits or reviews a carousel sees what is loading, being saved or being made, and on which slides.

## Problem

- "Salvando…" in the editor is small grey text that does not move.
- While files or pictures are made again only a text notice above the slides says so.
- The editor and the review page open with a lone spinner, and pictures appear out of nothing.

## Scope

- The slide editor and the review page. Three existing requests got a name, so that a page can tell they are on their way.

## Non-Goals

- The dialog to choose a picture, the shared atoms and all other dashboard screens.
- Addresses and caching of pictures.

## Waiting moments

| Where | Before | Now |
| --- | --- | --- |
| Editor: opening | lone spinner | shape of bar, slides, stage and panel |
| Editor: saving | small grey text | moving sign, check or warning, each with a colour, in a place of fixed width; on a phone on a line of its own |
| Editor: very short save | flicker | "Salvando…" for at least 0.6 s; the save does not wait |
| Editor: slides not drawn yet | spinner on the stage, empty small slides | shape of each slide |
| Editor: picture in a slide downloading | nothing | its place pulses |
| Editor: picture in a slide fails | broken picture | words on the slide, a mark on the small one |
| Editor: a run rewrites the slides | notice | notice and a sign on every slide |
| Editor: finished slides saved, files being made | notice, spinner on the button | also a sign on the changed slides, or on all when none is known |
| Editor: files made by the server | notice | notice and a sign on every slide |
| Editor: picture drawn again over an earlier one | nothing | sign on the slides the server names, or on all before it names one |
| Editor: picture asked for on one slide | line in the panel | also a sign on that slide, with the panel closed too |
| Editor: list of versions | empty dialog | lines in its place |
| Editor: seeing a version | nothing | the button shows it, the others are closed |
| Editor: newer slides or own changes on top | nothing | the button shows it, the other is closed |
| Editor: reading the picture requests | nothing | shape of the button |
| Editor: first picture of a slide, wish to the writer or designer, start of the pictures | already shown | unchanged |
| Review: opening | lone spinner | shape of slides, decision and texts |
| Review: a slide downloading | nothing | shape until it is there; the words for a missing one stay |
| Review: files being made | text beside the slides | also a sign on every slide |
| Review: "Refazer arquivos", another template | words on the button | also a sign on every slide |
| Review: another cover | words under the covers | also a sign on the first slide |
| Review: "Baixar imagens", "Refazer arquivos", blog draft | words only | moving sign on the button |
| Review: sending a wish | the approval button moved instead | the pressed button moves, the others are closed |
| Review: approving with a reason | the approval button moved instead | the pressed button moves |
| Review: blog text | one line of text | lines in its place |
| Review: saving a text, choosing a time, list of covers | words or nothing | unchanged, see the report |

## Acceptance Criteria

- [x] WHEN a change is saved THEN the bar SHALL show a moving sign, then a check, and nothing beside it SHALL move.
- [x] WHEN a save fails THEN the bar SHALL say so at once with its own colour and sign.
- [x] WHEN slides are being changed THEN those slides SHALL carry a sign over their earlier look, and lose it when the work ends or fails.
- [x] WHEN the editor or the review page opens THEN it SHALL show its own shape.
- [x] WHEN a picture downloads or fails THEN its place SHALL say so.
- [x] WHEN a button starts work THEN it SHALL show it and SHALL NOT be pressed twice.
- [x] WHEN a person asked for less motion THEN no sign SHALL move.

## Gherkin Scenarios

- `frontend/tests/features/loading-signs-editor-ae0769.feature`

## Decision Log

- 2026-12-28: files that are only "owed" get no sign: the API does not say whether anybody makes them, and the sign would stay after a failure.
- 2026-12-28: a run that ends its pictures does not mark all slides again once the server has named some.

## Progress Log

- 2026-12-28: built and looked at in a browser with made-up answers of the API.

## Files Touched

- `frontend/src/modules/slide-editor/`
- `frontend/src/app/dashboard/create/review/`
- `frontend/src/modules/publishing/distribution/` (review components, two hooks), `frontend/src/modules/editorial/workspace/hooks/` (names of two requests)
- `frontend/src/constants/` (loading-signs), `frontend/src/modules/carousel-presentation/` (names of the requests), texts in both languages

## Test Evidence

See `.agent/reports/AE-0769.dev-summary.md`.
