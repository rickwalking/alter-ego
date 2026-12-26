# AE-0713 — Lose no change, key press or click on the studio's pages

Status: In Development
Tier: T2
Priority: High
Type: Bug
Area: Frontend, Backend
Owner: Unassigned
Branch: fix/ae-0713-editor-and-review-bugs
Created: 2026-12-26
Updated: 2026-12-26

## Goal

The page problems found by the adversarial test of the studio are gone.

## Problem

- Approving a step said nothing about changes that waited in the slide editor. The next step ran on the old text. After an
  approval held by a score, the page asked for a correction that was already waiting in the editor.
- The title and subtitle of slides with points could not be clicked.
- What was typed after Enter on a slide was dropped.
- A change made offline was not saved when the connection returned.
- An autopilot turned on in one tab stayed "off" in another.
- The closed menu on a phone kept its links in the Tab order.
- Two versions of the same minute had buttons with one name.

## Scope

- The slide editor, the review page, the autopilot card, the menu, and the clickable area of the etiqueta template.

## Non-Goals

- Stopping an approval while changes wait. The page says it and leads to the editor; the person decides.

## Acceptance Criteria

- [x] WHILE changes in the slide editor can be applied and are not THE review page SHALL say so beside the approval.
- [x] THE editor SHALL open any text of a slide when it is clicked.
- [x] WHEN Enter is pressed in a text on the slide THE caret SHALL stay in it.
- [x] WHEN the connection returns THE editor SHALL save what waits.
- [x] WHEN the autopilot is turned on elsewhere THE page SHALL show it without a reload.
- [x] WHILE the menu is closed on a narrow screen THE menu SHALL be out of the Tab order.
- [x] THE versions of one minute SHALL have different names.

## Gherkin Scenarios

- `frontend/tests/features/page-bugs-ae0713.feature`

## QA Checklist

- [ ] Gates of the touched side
- [ ] On production, with the test company

## Progress Log

- 2026-12-26: found by the adversarial test on a local copy, each one reproduced. The click test fails without the fix of
  the template.
