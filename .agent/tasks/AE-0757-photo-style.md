# AE-0757 — Realistic photographs as a picture style

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0757-photo-style
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A carousel, or one slide of it, can have calm realistic photographs instead of drawings.

## Problem

- "Foto + Editorial" has a photo on the cover and flat drawings on the other slides. The owner wants this look and, next to it, one with photographs throughout.
- Nobody describes the picture of a new slide: its scene is only the title. The drawings of one carousel then repeat the same person at the same waste basket.

## Scope

- A seventh style, "Fotografia editorial" / "Editorial photo", wherever a style is chosen, in every studio.
- Dark or light and one quiet accent, from the palette of the carousel.
- A photograph without a described scene shows a moment of the title, another kind of picture on each slide.
- The designer knows the chosen style and says where realistic photos come from.

## Non-Goals

- Changes to the six styles there are, or to carousels made with them.
- Another rule for the cover: it stays the owner's photo where there is one.
- Pictures of named real people.
- The topic scout: it goes on proposing the older styles.

## Acceptance Criteria

- [ ] WHEN a person makes a carousel or asks for a picture THEN "Fotografia editorial" SHALL be offered wherever a style can be chosen, in every studio.
- [ ] WHEN it is chosen THEN the picture SHALL be asked for as a realistic photograph in the colours of the palette, without text, logos or real people.
- [ ] WHEN nobody described the pictures THEN neighbouring slides SHALL ask for different kinds of pictures, and each carousel SHALL start at another kind, the same on a rerun.
- [ ] WHEN one of the older styles is used THEN its prompt SHALL stay as it was.
- [ ] WHEN a person asks the designer for real photos THEN the designer SHALL name the style, and SHALL draw nothing when the style is all that is asked.
- [ ] Real pictures looked at through the usual service.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/photo_style_ae0757.feature`
