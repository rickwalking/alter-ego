# AE-0826 — The agents' replies, requests for changes, and the flow of the editor

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0826-replies-and-flow
Created: 2027-01-01
Updated: 2027-01-02

## Goal

A person reads the whole answer of an agent, a change they ask for reaches both languages, what was not changed is
said, and the page goes on with them.

## Problem

Found by an adversarial test of the studio:

- The answers of the agents are cut after 600 characters, in the middle of a word.
- The list of slide designs takes several screens of a phone.
- A change of one text asked of the writer changes one language only.
- A correction that names several slides can leave some out without saying so.
- The box to ask for a change of the texts disappears once the pictures are ready.
- Nothing says who changes the layout of a slide.
- Approving a slide leaves the person on it.
- After a change asked for below the editor, the slides show the texts from before it until the page is reloaded.

## Scope

- The stored answers of every agent, and the answer about a picture of one slide.
- The suggestion of the writer for one text, for both languages.
- The round on the texts and on the plan: which named slides stayed as they were.
- Asking for other texts while the pictures are reviewed.
- The editor: next slide after an approval, and slides read again after a run.
- The list of designs in both create forms.

## Non-Goals

- Changing the layout of a slide on request.
- The drawing of the slides, the research and the drafting.
- Answers stored before this change: what was cut is gone.

## Acceptance Criteria

- [x] WHEN an agent answers at length THEN the whole answer SHALL be shown; one beyond the limit SHALL end after a whole word with an ellipsis.
- [x] WHEN the writer suggests other words for a text that exists in both languages THEN the suggestion SHALL show both, and using it SHALL be one step to undo.
- [x] WHEN the other language stays as it is THEN the suggestion SHALL say so.
- [x] WHEN a request names slides that did not change THEN the answer SHALL name them.
- [x] WHEN the pictures are ready THEN a change of the texts SHALL still be possible to ask for, with the changes made in the editor kept.
- [x] WHEN a person wants another layout THEN the page SHALL say that the designer does not change it, and where the person can.
- [x] WHEN a slide was approved THEN the next slide without an approval SHALL be shown; a refused approval SHALL stay on its slide.
- [x] WHEN a run wrote other texts THEN the editor SHALL show them without a reload, and SHALL NOT drop unsaved changes.
- [x] WHEN the designs are listed on a phone THEN each SHALL take little room, with its preview, and be reachable by keyboard.
- [x] WHEN a text of an approved slide is opened THEN the page SHALL say that the slide has to be reopened before asking, and offer it; a refusal for that reason SHALL say so.
- [x] WHEN new texts arrive THEN the editor SHALL stay on the slide and language that were open, as far as they still exist.
- [x] WHEN a request names a slide the carousel does not have THEN the answer SHALL say so, also when nothing changed.
- [x] WHEN a request wants a slide left as it is THEN the answer SHALL NOT count it as not done.
- [x] WHEN a point is to be taken out of a list that needs it THEN the writer SHALL be told to replace it with another supported point, or to say that the slide needs that number, and never to repeat a point.

## Gherkin Scenarios

- `backend/tests/features/replies_and_requests_ae0826.feature`
- `frontend/tests/features/replies-and-flow-ae0826.feature`

## Implementation Plan

- New prompt versions `slide_reword/v3` and `carousel_text_revision/v4`; the released ones stay as they are.
- No migration: the answers are JSON in the workflow state.

## Decision Log

- 2027-01-01: the limit of an answer is a safety limit and not a layout limit, so it is raised and cuts after a whole word.
- 2027-01-01: one request back to the writer when a named slide is missing in its answer, then the answer counts as it is.

## Progress Log

- 2027-01-02: four findings of a test with a real writer added: approved slides, the open slide, slides that do not exist, needed points.
- 2027-01-01: each fault traced in the code; the new tests fail on the code before the change.

## Files Touched

See the pull request.

## Test Evidence

See `.agent/reports/AE-0826.dev-summary.md`.
