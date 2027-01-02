# AE-0830 — What the writers may write fits every slide design

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Backend
Owner: Unassigned
Branch: fix/ae-0830-text-fits-design
Created: 2027-01-02
Updated: 2027-01-02

## Goal

A slide written within the limits of its contract fits the design the company chose, so its approval is never refused for a
text nobody changed.

## Problem

The film design refused a summary with a text and three points as too large, though a third of the slide was free. The list
shares out the free room between its points, and the sum of the shares was 0.0000000000001 pixels over the room.

Measuring every design against the contracts found slides that really had no room: four long points in three designs and a
long title in one.

## Scope

- The film design allows for the rounding.
- The market poster, the valley, the street and the echo get a closer composition for the longest texts, tried last.
- A test draws the longest slide of each type in every design, with the limits read from the contracts.

## Non-Goals

- The limits of the contracts, the prompts and the check of the editor.
- The smallest size of a text to read, which stays 34 pixels.
- The studio's own templates, which are not design families.

## Acceptance Criteria

- [x] WHEN a cover, text, summary, checklist or closing slide is at the limits of its contract THEN every design SHALL fit it, in both languages, with three and four points.
- [x] WHEN the shares of the free room add up to a hair more than the room THEN the slide SHALL fit.
- [x] WHEN a design had room for a slide THEN the slide SHALL be drawn as before.
- [x] WHEN a design cannot hold what a contract allows THEN a test SHALL fail and name the slides.

## Gherkin Scenarios

- `backend/tests/features/text_fits_design_ae0830.feature`

## Implementation Plan

- Compositions are added after those that exist. No migration, no model call, no prompt.

## Decision Log

- 2027-01-02: the designs make room, and the limits stay. Limits for each design would have to reach every writer, the
  shorten step and the editor, and a design can be changed after the texts are written.
- 2027-01-02: where the texts need its place, the photo of a list is not shown. The designs already did that.
- 2027-01-02: the rounding is allowed for only after every composition was tried without it, so no finished carousel changes.

## Progress Log

- 2027-01-02: cause found, designs measured, built, pictures drawn.

## Files Touched

See the pull request.

## Test Evidence

- `backend/tests/unit/application/test_text_fits_design_ae0830.py`
- `backend/tests/integration/test_text_fits_design_ae0830.py`
