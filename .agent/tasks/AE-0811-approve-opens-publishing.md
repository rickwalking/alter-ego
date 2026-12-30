# AE-0811 — After approving, the publish buttons are out of sight

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: fix/ae-0811-approve-opens-publishing
Created: 2026-12-30
Updated: 2026-12-30

## Goal

A person who approves a carousel lands on the buttons that publish or schedule it, without a click or a reload.

## Problem

Reported on the live site: "Once I click on approve, it should switch on the screen to the Lauren agent to schedule or
publish. Currently I need to click on the tab again in order to see the buttons."

Repeated on a local stack, in the personal studio on a phone (390 px) and on a laptop (1366x640):

- The approve button is at the end of the reviewer's column, below what was found. After the approval the column is
  replaced by the publishing one, but the page stays scrolled where the button was. "Publish now" and "Schedule" are
  then above the visible part (139 px on the laptop, 124 px on the phone). A click on the tab scrolls to the top, which
  is why it seems to bring the buttons. The keyboard focus is lost with the pressed button.
- A state that was read before the approval and answers after it put "Approve carousel" back while the approval ran.
- An approval told by the live events while the page still believed that the carousel waits was not read again, so the
  page knew "approved" but not "may be published" and showed neither the decision nor the buttons.

## Scope

- The review and publish page, and the state of the workflow it reads.

## Non-Goals

- What an approval does on the server. It publishes and schedules nothing.
- Moving on before a step is finished: the slides step stays open while its pictures are drawn.

## Acceptance Criteria

- [x] After an approval the page shows and focuses who works on it, and then the publish buttons, by itself.
- [x] The same on a phone, with the keyboard and for a screen reader, in Portuguese and English.
- [x] A failed approval stays on the review and shows the error.
- [x] Nobody is moved who opened another tab, chose something else on the page, or opens a carousel that is already approved.
- [x] An older answer of the server never brings a decision back that was already made.
- [x] Approving sends nothing to a publish or schedule address.

## Gherkin

`frontend/tests/features/approve-opens-publishing-ae0811.feature`

## Affected Areas

- [ ] Backend
- [x] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-30

Cause found and repeated in the browser; fixed on the branch.

## Files Touched

See `.agent/reports/AE-0811.dev-summary.md`.

## Test Evidence

See `.agent/reports/AE-0811.dev-summary.md`.

## QA Report

Pending.

## Blockers

None.
