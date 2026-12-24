# AE-0682 — Let a person get a slide past the voice check

Status: Done
Tier: T2
Priority: High
Type: Bugfix
Area: Cross-cutting
Owner: Unassigned
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0682-person-edit-passes-voice
Parent: AE-0645
Created: 2026-12-23
Updated: 2026-12-23

## Goal

A slide that a person rewrote by hand can be approved on a company's carousel.

## Problem

At the content step the edits are saved with the approval, and a voice score under 70 disables the approval. When the
automatic fix does not reach 70 the person can only ask for a revision of the step. In the tenth real run three slides
stayed under 70 after three fixes. The judge also gave one unchanged closing slide 58, 62 and 50.

## Scope

The approval of the content step on a company's carousel: the server's check, the page's check and its notices, and
which slides the automatic fix picks.

## Acceptance Criteria

- [x] WHEN a person changes the text of a held slide THE voice score of the old text SHALL NOT stop the approval.
- [x] WHEN that text breaks a claim, wording or format rule THE approval SHALL still be refused.
- [x] WHEN a slide was not changed by a person THE voice check SHALL hold as before.
- [x] WHEN a personal carousel is approved THE behavior SHALL be the same as before.

## Non-Goals

- Lowering the minimum voice score.

## Decision Log

- 2026-12-23: the owner approved it, for the insurance studio. Text no judge accepted goes through on a person's
  responsibility.
- The slide's score entry keeps the fingerprint of the person's words. The low score stays visible, and holds again as
  soon as the slide says something else. The page only gets the marks that still hold.
- Only a change of the Portuguese words counts, the text the judge reads. New bold, punctuation, capitals or English does
  not, nor does what the server strips from a submitted text.
- The automatic fix does not rewrite a person's text for its voice; it still does for a broken rule. When that changes
  the Portuguese words, the text is the model's and is scored again.

## Progress Log

- 2026-12-23: found while rehearsing the beta presentation.
- 2026-12-23: seen again in the eleventh real run. One slide stayed at 68 of 70 after three presses of the fix and
  blocked the carousel. The opening slide passed (62 to 72) with flatter text than the one that was held.
- 2026-12-23: built. The approval and the save without approval both keep the mark.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/claims_approval.py` (the rule), `persona_slide_scoring.py`,
  `slide_fix_service.py`, `slide_fix_targets.py`, `editorial_workflow_service_helpers.py`
- `backend/src/rag_backend/agents/carousel_review_updates.py`, the presentation port, the resume route's checks
- `frontend/src/app/dashboard/create/workspace/person-text.ts`, `create-workflow-panel-state.ts`, the approval notices
- `docs/deployment/PRESENTER_SCRIPT.md`

## QA Report

An independent review on 2026-12-23 found one high, two medium and two low defects: stripped parentheses counted as a
rewrite, the fix button dropped the mark or rewrote for the voice, and the page and the server could disagree. All are
fixed, each with a test.

A second review found one more medium defect: the fix button could replace a person's text for a higher score alone. It
now has to break fewer rules. One low point is accepted: with text the server strips on save, such as "contrato(s)", the
page can open the approval and the server then refuses it.

## Test Evidence

- In a browser, with stand-in models: the carousel blocked in the eleventh real run was rewritten by hand on slide 2 and
  went on to the images and the PDF in both languages. A banned phrase was refused.

- `backend/tests/unit/agents/test_person_text_passes_voice_ae0682.py` (real workflow engine, fake models)
- `frontend/src/app/dashboard/create/workspace/person-text.test.tsx`
- Mutation: CI only.

## Final Summary

Shipped to production on 2026-12-23.
