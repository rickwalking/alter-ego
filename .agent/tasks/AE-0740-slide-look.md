# AE-0740 — Change how a slide looks in the editor

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0740-slide-look
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person changes the background, the filter, the shade, the label and the letters of a slide in the editor, sees it at once, and gets the same in the files.

## Problem

- The editor changes texts and their size, nothing else.
- A picture that hides a text can only be made again.
- Words cannot be made bold, italic or coloured without a new draft.

## Scope

- One look per slide, saved in the draft with its versions and undo, drawn by the code that makes the files.
- Background: picture, gradient or colour. Picture: seven filters, zoom, place, light and colour, blur.
- Shade: direction, strength, colour, where it begins and ends, or none.
- A label of a few words above the title, in each language.
- Weight, slant, side and colour of a text; bold, slant and colour of selected words.
- Larger letters: up to eight steps.
- The look on every slide at once.
- A check that every text shows on what is behind it. A slide where one does not cannot be approved.

## Non-Goals

- Other font families, uploaded pictures, new pictures from the editor, frames and more layers. The record leaves room for them.
- Backgrounds for a template that draws its own objects.

## Acceptance Criteria

- [x] WHEN a look is changed THEN the slide SHALL show it at once and the files SHALL show the same.
- [x] WHEN a slide has no look THEN its page and its hash SHALL be as before.
- [x] WHEN a slider moves THEN one undo SHALL take the whole move back.
- [x] WHEN a background of colour is chosen THEN the texts SHALL take a colour with a contrast of at least 4.5:1 on it.
- [x] WHEN a text has less than 4.5:1, or 3:1 when large, over what is behind it THEN the page SHALL say so and the approval SHALL be refused.
- [x] WHEN words are styled THEN emphasis in them SHALL stay, and the style SHALL go when the words do.
- [x] WHEN a value cannot be drawn THEN the API SHALL refuse it.
- [x] WHEN a text changes THEN a style SHALL stay on the words it was given to, and go when they do.
- [x] WHEN a slide has a colour in the place of its picture THEN a picture that was not made SHALL not hold it.
- [ ] Seen on the live site: a carousel styled, approved and exported.

## Gherkin Scenarios

- `backend/tests/features/slide_look_ae0740.feature`
- `frontend/tests/features/slide-look-ae0740.feature`

## Progress Log

- 2026-12-27: model, drawing, check and page written. Tried in a real browser over Postgres: twenty quick moves of the zoom were nine saves and one step to undo.
- 2026-12-27: tests written; one of them reads the drawn slide in the exporter's browser.
- 2026-12-27: full local run. Two tests and two page gates failed and are fixed: a test that did not know the new field, the list of routes, a circular import and a doubled control.
- 2026-12-27: a second check in the browser found that a style moved to another equal word when one was typed before it, and that a slide of colour still asked for its picture. Both fixed; also a line for a label written in one language only.
