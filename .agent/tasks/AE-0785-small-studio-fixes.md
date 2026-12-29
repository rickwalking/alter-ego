# AE-0785 — Small faults of the studio

Status: In Development
Tier: T2
Priority: Medium
Type: Bug
Area: Cross-cutting
Owner: Unassigned
Branch: fix/ae-0785-small-studio-fixes
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Ten small faults reported by the test users of the studio are confirmed one by one, and the real ones are fixed.

## Problem

Each report was checked in the code, the logs and the stored data before any change.

### Confirmed and fixed

- **English menu words on the Portuguese screen.** The Portuguese texts had "Workflow", "Analytics", "Dashboard", "Outline", "Score" and "Brief".
- **Typed text disappears.** The box of the revision request was emptied when the request before it ended, with whatever had been written meanwhile.
- **Summary items cut off.** Items filled from the outline were cut to the limit in the middle of a phrase before a model saw them, so the check found nothing wrong. They stay whole now, and the repair asks the model to shorten them. What nobody shortens is cut at a finished sentence when there is one.
- **Narrow control on a phone.** "Remove the color" was 31 pixels wide.
- **404 in the console.** The page read the workflow state while the start was still being asked for.
- **Silent theme select.** A failed read of the palettes left only the automatic theme, without a word.
- **Failed chat search.** It said that no conversation was found.
- **A review test hangs without the React Compiler.** Its helper gave the page a new function on each render, so the page read the carousel again without end. The app passes a stable function and is not affected.

### Not confirmed

- **Language falls back to English on reopening.** The choice is kept in a cookie for a year. The tester restored a saved login without that cookie.
- **Broken list numbering on a slide 6.** The stored text has paragraphs that begin with quantities ("2 spreads", "3 fornecedores"). It is no numbered list.

## Scope

- The eight confirmed faults above, each with a test.

## Non-Goals

- Changes to texts already stored in carousels.

## Acceptance Criteria

- [x] Each fixed fault has a test.
- [x] Every visible text is there in PT and EN.
- [x] A text the author wrote is never cut.

## Gherkin Scenarios

`backend/tests/features/whole_filled_items_ae0785.feature` and `frontend/tests/features/small-studio-fixes-ae0785.feature`.

## Affected Areas

- Backend: the content gate repair and the fill of missing items.
- Frontend: Portuguese texts, workflow hook, create form, chat sidebar, slide editor color field.
- Database: none.
- Prompts/LLM: no prompt file changed. A carousel whose filled items are too long gets a repair call.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Test Evidence

Details and gate lines: `.agent/reports/AE-0785.dev-summary.md`.

- Passed locally on `83748b653`: the fast backend and frontend gates and the affected backend tests.
- Failed locally: `frontend:test`, one test of 4,386, which read temporary files of another test. It passes alone.
- Only in CI, all green: the backend suite with coverage, migrations and schema drift, the frontend build and mutation.
- In Development until those gates pass locally.

## Decision Log

- "Chat" stays: it is the name of the screen in Portuguese too.
- The review test fix has no scenario: it changes only a test helper.

## Blockers

None.
