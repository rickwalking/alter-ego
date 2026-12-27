# AE-0739 — The person who works on a carousel says what they are doing

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0739-agent-status
Created: 2026-12-27
Updated: 2026-12-27

## Goal

While a carousel is made, the page shows the portrait and the name of who has it, and one line in their words about what is really happening.

## Problem

- The box says "Etapa em execução" and "gerando conteúdo", which tells nothing.
- After a reload the page does not know which step runs.
- Every run is called slow after five minutes. Writing the texts takes up to 35.

## Scope

- Each step tells its work with the facts it knows: the site, the sources kept, the slides written.
- The workflow state names the work and the step that is made, so a page that opens later shows the same.
- The box on the workflow page, also while the step waits for its turn.
- The usual time of each step, measured on the live site.

## Non-Goals

- The board card and the slide editor.
- A second search when few sources are found.
- A notice when the carousel is ready.

## Acceptance Criteria

- [x] WHEN a step does something THEN the page SHALL show who does it, by portrait and name, and one line in first person.
- [x] WHEN a fact was not told THEN the page SHALL not show one.
- [x] WHEN the page is loaded again THEN it SHALL show the same person and the same work.
- [x] WHEN the step waits for its turn THEN the person of the step SHALL say how many are ahead, without a ring or a clock.
- [x] WHEN a run takes longer than its own step usually does THEN the page SHALL say so and offer to check.
- [x] WHEN a company renamed a person THEN the new name SHALL show.
- [x] WHEN reduced motion is asked for THEN the ring SHALL not move, and the clock SHALL not be read aloud.
- [ ] Each step seen on the live site with a real carousel.

## Gherkin Scenarios

- `backend/tests/features/run_work_ae0739.feature`
- `frontend/tests/features/agent-status-ae0739.feature`

## Progress Log

- 2026-12-27: server, box and texts written; seen in Portuguese and English, on a desktop and a phone, with and without motion.
- 2026-12-27: full local run done; pull request opened.
- 2026-12-27: review by a second session: the step was named one too far once it ran, counts could arrive out of order, and rewriting a slide too close to another was not told. All three fixed, with tests.
- 2026-12-27: second round of that review: the researcher shows from the click on start (the live updates now stay open before a carousel has a state), and the last step no longer says that ready pictures are being drawn.
