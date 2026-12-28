# AE-0758 — Change the colours of a slide

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0758-colors
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person changes the colour of every part of a slide in the editor, in every studio, and sees it at once.

## Problem

- A text, some words, a label, a shade and a background can have a colour. The icons, numbers, highlights and boxes of the template cannot.
- A company's studio has no "Visual" tab, so nothing but a text can be coloured there.
- A chosen font or colour shows only 2 to 3.5 seconds later, without a sign that it is coming.

## Scope

- One colour each for all texts of a slide, for icons, numbers and highlights, and for boxes and labels. In a company's studio also for the ground of the slide.
- "Use on all slides" takes the colours along.
- Every colour picker offers the template's colours and those already used in the carousel.
- The check for readable texts looks at these slides too.
- A font, a text colour and the colours of the parts show at once, before the slide is saved.

## Non-Goals

- A colour for one single icon or box; that comes with moving and adding items.
- Colours for the drawn objects of the company template.
- Changing the palette a new carousel starts with.

## Acceptance Criteria

- [ ] WHEN a person colours texts, icons and numbers, or boxes THEN the slide SHALL show it at once and the files SHALL have the same colours.
- [ ] WHEN a carousel is of a company THEN the same colours and the ground SHALL be offered, and the files SHALL be made with them.
- [ ] WHEN a colour hides a text THEN the slide SHALL not be approved and the person SHALL be told.
- [ ] WHEN a person uses the look on all slides THEN the colours SHALL go along, and one undo SHALL take them back.
- [ ] WHEN a colour is taken away THEN the template's own SHALL be back.
- [ ] WHEN nobody coloured a slide THEN its page and files SHALL stay as they were.
- [ ] WHEN a font is chosen THEN the text SHALL have it without waiting for the save.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/slide_colors_ae0758.feature`
- `frontend/tests/features/slide-colors-ae0758.feature`
