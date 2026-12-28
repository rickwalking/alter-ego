# AE-0756 — Choose the font of a text

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0756-fonts
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person chooses the font of a text in the editor, and the files have exactly that font.

## Problem

- Weight, italic and colour can be chosen, the font not.
- A page that cannot reach the font server is drawn in another font without a word.

## Scope

- Twelve families from Google Fonts, by link. No font file is kept here.
- Only the weights and the italic a family has are offered.
- For one text, or for all texts of the carousel.
- The exporter waits for the chosen fonts. When one does not come, it stops and says so.
- In a company's studio a chosen font, colour or size no longer counts as generic design, and only texts a person coloured are checked for readability. Until now a colour or an extreme size chosen there stopped the files.
- Both templates: the one of the companies measures its text, so it takes the width of the family into account.

## Non-Goals

- Font files of a company's own.
- Another font for some words of a text.

## Acceptance Criteria

- [x] WHEN a person chooses a font THEN the slide SHALL show it at once, and the files SHALL have the same one, in every weight and italic offered, with Portuguese accents.
- [x] WHEN a family has no italic or no such weight THEN it SHALL not be offered, and none SHALL be imitated.
- [x] WHEN a chosen font cannot be loaded THEN no files SHALL be made, the person SHALL be told and SHALL be able to try again.
- [x] WHEN nobody chose a font THEN the page SHALL stay as it was, without a request for one.
- [x] WHEN the site is open THEN it SHALL be allowed to reach only the two addresses of Google Fonts for fonts.
- [x] WHEN a carousel is of a company THEN the same fonts SHALL be offered.
- [x] WHEN a person chooses a colour, a font or a size in a company's studio THEN the files SHALL be made, and the same change by the template SHALL still stop them.
- [x] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/slide_fonts_ae0756.feature`
- `frontend/tests/features/slide-fonts-ae0756.feature`
