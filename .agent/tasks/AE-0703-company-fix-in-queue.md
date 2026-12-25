# AE-0703 — Run a company's automatic slide fix in the generation queue

Status: In Development
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0703-company-fix-in-queue
Created: 2026-12-25
Updated: 2026-12-25

## Goal

A company whose slides are held by a check can press "Fix issues automatically" and get the slides fixed.

## Problem

On the live site on 2026-12-25, a test company's carousel had three slides under the voice minimum of 70. The button ran
for about two minutes and failed with "The automatic fix could not be applied. Try again.". The models were still working:
the fix may take 240 seconds, but the connection was cut at about 125 seconds and the work was lost. The company could not
approve and had to rewrite the slides by hand. Only carousels of a company use this fix.

## Decisions

- The request runs the deterministic repair, then queues the model fix and answers at once. The generation worker runs it.
- The queued fix is a `workflow_resume` run with the action `company_fix`, so the line per company (AE-0700), the waiting
  banner, the heartbeat and the recovery of a dead run all apply to it.
- Without the limit of a web request, the fix uses the same attempts as the autopilot's fixer (three fast, two with the
  reasoning model), for at most 15 minutes.
- Whatever the fix does, the content review opens again. A worker that dies during a fix leaves an open review too.
- Nothing is queued when no check holds a slide.

## Scope

- The repair request, the worker's run of a company's fix, and the button.

## Non-Goals

- Telling the company which slides the fix changed once it ends; the review shows the slides that still fail.
- Raising the share of company slides that pass the voice check on the first draft.

## Acceptance Criteria

- [x] WHEN a company asks for the automatic fix THE request SHALL answer without waiting for a model.
- [x] WHILE the fix waits or runs THE carousel SHALL show as in progress and refuse a second fix.
- [x] WHEN the fix ends, with or without fixed slides, THE content review SHALL be open again.
- [x] IF the fix breaks THEN the slides SHALL keep their text.
- [x] WHERE no slide is held THE request SHALL queue nothing.
- [x] A personal carousel SHALL be repaired as before.

## Gherkin Scenarios

`backend/tests/features/company_fix_in_queue_ae0703.feature`

## QA Checklist

- [ ] Backend and frontend gates
- [ ] On production: the fix of a held slide ends and the review opens

## Progress Log

- 2026-12-25: found during the live test of a company's carousel; implemented with tests.

## Files Touched

- `backend/src/rag_backend/api/routes/carousels/repair.py`, `repair_queue.py`, `deps.py`
- `backend/src/rag_backend/application/services/carousel/company_slide_repair.py`, `resume_phase.py`,
  `editorial_workflow_resume_runner.py`, `slide_fix_service.py`
- `backend/src/rag_backend/modules/editorial/infrastructure/company_slide_fix.py`
- `frontend/src/modules/editorial/workspace/components/auto-repair-button.tsx`

## Test Evidence

See the dev summary.
