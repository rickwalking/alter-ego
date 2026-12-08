# AE-0642 — A slide edit keeps the final review gate open

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Pedro
Branch: fix/publish-page-final-approve
Created: 2026-12-08
Updated: 2026-12-08

## Goal

Editing slide text on a carousel waiting at the final review keeps it waiting there, so the publish page still offers
"Publicar agora" on Instagram.

## Problem

2026-12-08: the owner edited the slide headers and text of carousel a5166221 ("A Apple pode criar uma App Store só para
agentes de IA") while it waited at the final review. Afterwards the publish page showed no Instagram publish button.

`CarouselWorkflowEngine.patch_parked_checkpoint` writes the edited copy with `aupdate_state(..., as_node=None)`. That
starts a new checkpoint, and the open final-review interrupt (a pending write of the previous checkpoint) does not carry
over. `get_state` then sees `next=('final_review',)` with no interrupt and reports `phase_status=approved` (the value the
images node left). AE-0624 offers publish-now only at `final_review` + `awaiting_human`, so the button disappeared. Prod
history: the checkpoint at 2026-12-07 15:41 held 1 interrupt; the first slide edit at 2026-12-08 16:01 held 0.

The same loss hits the `approved_hold` park on an approved carousel. Its status still reads correctly, but the open
interrupt is gone.

## Scope

- After patching, replay the pending gate node when it had an open interrupt and is one of the two nodes whose first
  statement is `interrupt()` (`final_review`, `approved_hold`), so the gate re-opens with no side effect.
- Integration tests through the real graph + SQLite checkpointer.
- One-off prod repair for the one affected carousel (a5166221), with the owner's OK.

## Non-Goals

- Dashboard scheduling of Instagram posts (separate feature ticket).
- Changing how phase nodes other than the two pure gates are patched.

## Acceptance Criteria

- [ ] A slide edit at the final review leaves the workflow at `final_review` / `awaiting_human` with one open interrupt.
- [ ] Approving after such an edit yields `approved_for_publish` and keeps the edited copy.
- [ ] A slide edit on an approved carousel keeps the `approved_hold` park and its interrupt, and stays approved.
- [ ] A thread with no pending node is not patched.
- [ ] Carousel a5166221 shows "Publicar agora" again after the repair.

## Repro Steps

1. Drive a carousel to the final review (awaiting the owner).
2. Edit a slide heading from the publish page and save.
3. Reload the publish page: no "Publicar agora" button; workflow state reports `phase_status=approved`.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-08

Ticket created. Root cause confirmed on prod checkpoint history and reproduced on LangGraph 1.2.5. Fix + tests written;
the new tests fail without the fix (interrupt count 0) and pass with it. Prod scan: a5166221 is the only carousel whose
final-review / approved-hold gate lost its interrupt.

## Files Touched

- `backend/src/rag_backend/agents/carousel_workflow_engine.py`
- `backend/tests/features/slide_edit_keeps_review_gate.feature`
- `backend/tests/integration/test_slide_edit_keeps_review_gate.py`

## Test Evidence

Pending.

## QA Report

Pending.

## Blockers

None.
