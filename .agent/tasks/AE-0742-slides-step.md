# AE-0742 — Texts and pictures are one step that opens in the editor

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0742-slides-step
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person edits the slides as they will be published from the moment the texts exist, sees each picture arrive, and approves once.

## Problem

- Texts, design and pictures are three waits with a long form each, and the drawn slides come last.
- The editor is a page of its own that the steps only link to.
- Nothing on the board says who works on a carousel.

## Scope

- One step, "Slides", in the place of "Content" and "Images". Links to the earlier two open it.
- The pictures of a new carousel start by themselves once the texts pass the checks.
- Texts and look can be changed while pictures are drawn. The rail and the slide say which picture is drawn, waits or is there.
- One approval at the end. A slide without its picture cannot be approved, unless a colour takes its place.
- Another version of all texts, or of all pictures, from the same step.
- The forms of content, design and images are removed.
- The board card shows the person of the team who works on it.

## Non-Goals

- A new phase in the workflow, or any change to Telegram and the owner's autopilot.
- A new picture for one slide, uploads and other font families.

## Acceptance Criteria

- [x] WHEN the texts of a new carousel pass the checks THEN its pictures SHALL be made without an approval.
- [x] WHEN a check holds the texts THEN no picture SHALL be made and the editor SHALL say why and let a person start them.
- [x] WHEN the voice score holds the texts THEN the editor SHALL name each slide under the minimum with its score.
- [x] WHEN a text is changed while pictures are made THEN it SHALL be saved, and the picture of the slide SHALL stay.
- [x] WHEN a run may write the texts THEN the editor SHALL not take changes.
- [x] WHEN a picture is missing THEN its slide SHALL not be approved, and the carousel not finished.
- [x] WHEN every slide is approved THEN one approval SHALL lead to the final review with the edited slides.
- [x] WHEN a carousel is older, or belongs to the owner's autopilot THEN its pictures SHALL wait as before.
- [x] WHEN a run works on a carousel THEN its card on the board SHALL name who works.
- [ ] Seen on the live site: a new carousel from its texts to the final review with one approval.

## Gherkin Scenarios

- `backend/tests/features/slides_step_ae0742.feature`
- `frontend/tests/features/slides-step-ae0742.feature`

## Progress Log

- 2026-12-27: starts, editing rules and the approval written, then the step, the board card and the removal of the forms.
- 2026-12-27: tried in a real browser over Postgres, on a computer and a phone, in two studios. Changed after that: the line of who works has no box, the slide is larger on a phone, and the list of steps moves to the open one.
- 2026-12-27: the second check found the editor closed once the workflow had reached the pictures inside the approval of the design. The step the decision was taken at counts now, and a test covers a change and a reload there.
