# AE-0745 — Feedback on the research and the slide plan is read, done and answered

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: fix/ae-0745-feedback-research
Created: 2026-12-27
Updated: 2026-12-27

## Goal

What a person writes at the research and at the slide plan changes exactly that, and the agent of the step says what came of it.

## Problem

- Feedback on the slide plan never reached the model: a new plan was made without it, and slides that were good were lost.
- Pages about another case of the same company stayed in the research, and nobody was told when nothing was about the topic.
- What a person wrote was sent to the search engine as it was. "Não gostei" became a search.
- Nobody could take a source out.

## Scope

- A note on the plan is given to the planner with the present plan. It returns only the slides it changes; the code keeps the others as they were.
- A fast model reads the sources before they are summed up and leaves out the ones about something else. If it fails, the pages stay.
- The researcher reads a note first: it searches its own questions, takes sources out, sums up again in another way, or asks back.
- A button takes a source out. This asks no model and counts no round. The studio's own sources stay.
- The newest answer of each step is kept in the carousel's state and shown on the page.
- The autopilot stops when nothing is about the topic.

## Non-Goals

- Answers to feedback on the texts of the slides, and checking claims against their source: next ticket.
- Not counting a round when the agent only asks back.

## Acceptance Criteria

- [x] WHEN a note names a slide of the plan THEN the others SHALL stay exactly as they were.
- [x] WHEN a wish cannot be met THEN the planner SHALL say why and the plan SHALL stay.
- [x] WHEN a page is about something else THEN it SHALL not reach the research.
- [x] WHEN nothing is about the topic THEN the person SHALL be told and the autopilot SHALL wait.
- [x] WHEN a person takes a source out THEN it SHALL not come back with a later search.
- [x] WHEN a round ends THEN the page SHALL say what the agent did.
- [ ] Seen on the live site: a named slide changed, a source taken out.

## Gherkin Scenarios

- `backend/tests/features/feedback_rounds_ae0745.feature`
- `backend/tests/features/research_again_ae0733.feature`
- `backend/tests/features/approved_outline_kept_ae0678.feature`
- `frontend/tests/features/feedback-rounds-ae0745.feature`

## Progress Log

- 2026-12-27: found that both outline prompts always got an empty note; built the revision, the reading of sources and the answers on the page.
