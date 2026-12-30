# AE-0777 — A change asked of the writer leaves the other texts alone

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0777-lia-changes
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person who asks for one change of the written slides gets that change, in both languages, and nothing else.

## Problem

- A note on the texts drafted every slide again, or every slide it named, in both languages.
- Exact words a person gave were not used, and a memory the author never told could appear.
- What was changed by hand in the slide editor was replaced.
- Nobody said what was changed and what was not.

## Scope

- The writer answers with the texts that change; the code applies only those, on the slides the wish may reach.
- It uses the exact words it was given, makes up no fact or memory, refuses a false claim, and says so.
- Changes saved in the slide editor are applied before the wish.
- All texts are written again only when the person asks for that.

## Non-Goals

- A retry of a blocked check and the notes of the autopilot: they work as before.
- Adding or removing list items, or changing pictures, with a wish.
- Made-up memories in the first draft (AE-0778).

## Acceptance Criteria

- [x] WHEN a wish is about one text THEN every other text SHALL stay letter for letter, in both languages.
- [x] WHEN the answer changes a slide the wish does not reach THEN that change SHALL be left out.
- [x] WHEN a wish cannot be met THEN no text SHALL change and the writer SHALL say why.
- [x] WHEN one language alone changes without being asked THEN the writer SHALL be asked for the other.
- [x] WHEN changes made by hand are saved THEN the round SHALL start from them.
- [x] WHEN a person wants all texts written again THEN the slides SHALL be drafted again.
- [x] Tried with the real model.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/text_changes_ae0777.feature`
- `frontend/tests/features/text-changes-ae0777.feature`

## Implementation Plan

- A prompt and an agent that return only the changed texts.
- One step before the drafting that applies them and stores the writer's answer.
- The resume route adds the saved changes of the slide editor to the wish.

## Decision Log

- 2026-12-28: the code, not the model, keeps the other texts, so no answer can rewrite them.
- 2026-12-28: an answer in one language only is sent back once, then taken as it is.

## Progress Log

- 2026-12-28: built with tests.
- 2026-12-28: tried with a real model by a second session, seven cases as expected.

## Files Touched

- `backend/src/rag_backend/agents/text_revision.py`
- `backend/src/rag_backend/agents/prompts/carousel_text_revision/`
- `backend/src/rag_backend/application/services/carousel/text_wish.py`
- `backend/src/rag_backend/application/services/carousel/phase_artifact_runner.py`
- `backend/src/rag_backend/api/routes/carousels/revise_with_edits.py`
- `frontend/src/app/dashboard/create/workspace/`

## Test Evidence

See `.agent/reports/AE-0777.dev-summary.md`.
