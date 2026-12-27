# AE-0738 — Every slide looks finished

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0738-slides-look-finished
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A new carousel has a picture on every slide but the closing card, and every text on it can be read on a phone.

## Problem

- Several slides of a finished carousel had no picture and nothing said so.
- The box above the title of slide 1 held the whole topic in very small letters.
- The picture of slide 1 had empty bands. The style texts ask for a wide panorama, and the slide is tall, so half of the scene was cut off.
- Small texts were under 24 pixels, and some were hard to tell from the picture.

## Scope

- New versions of the three presentation contracts. The released ones do not change.
- Tall pictures, asked for without the wide wording.
- A look for the new contracts: the shade belongs to the text, small texts are larger, the subject is short or absent, and the audience is not written.
- The editor and the failure notice name the slides without a picture.

## Non-Goals

- Changing a carousel made before.
- Choosing, uploading or filtering a picture in the editor.
- Pictures for a template that draws its own objects.

## Acceptance Criteria

- [x] WHEN a new carousel is planned THEN every slide but the closing card SHALL have a picture of its own.
- [x] WHEN a picture is asked for THEN it SHALL be tall and SHALL not ask for a wide frame.
- [x] WHEN a slide is drawn THEN no text SHALL be under 24 pixels, and its contrast SHALL be at least 4.5:1, or 3:1 for large text.
- [x] WHEN the subject is longer than 30 characters or is the whole topic THEN slide 1 SHALL not show it.
- [x] WHEN a cover shows the owner's photo THEN the title, the text below it and their shade SHALL end in the top 28 percent of the slide, with the longest title the rules allow, and only the two small texts at the bottom SHALL have a shade of their own.
- [x] WHEN a colour of the deck is hard to read THEN highlighted words and slide numbers SHALL move only as far from it as reading needs.
- [x] WHEN a picture is missing THEN the editor and the failure notice SHALL say so and offer a new try.
- [x] WHEN a carousel uses an earlier contract THEN its drawing and its picture requests SHALL not change.
- [ ] Time and cost of the extra pictures measured on the live site.

## Gherkin Scenarios

- `backend/tests/features/full_picture_slides_ae0738.feature`
- `frontend/tests/features/missing-pictures-ae0738.feature`

## Progress Log

- 2026-12-27: contracts, pictures, look and notices written; sample decks measured in both languages, on light and dark colours, over real, white and black pictures.
- 2026-12-27: full local run done; pull request opened.
- 2026-12-27: a second look at real covers found a title over the owner's face, a shade over the photo and lost deck colours. All three are fixed and have a test.
