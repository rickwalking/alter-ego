# AE-0779 — A correction made at the research holds for every text

Status: Review
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0779-corrections-hold
Created: 2026-12-28
Updated: 2026-12-28

## Goal

What a person corrects at the research review, and a false claim in the topic itself, is right in the outline and in
every text after it.

## Problem

- A safety correction accepted at the research was gone in the outline, which is planned from the topic and the
  summaries of the sources.
- A topic that said something false was repeated, and even made stronger, by the research.

## Scope

- The finished research is read once more. What every text must respect is kept with the carousel.
- The corrections go first in what the outline, a change of the outline and the check of the texts are told.
- A false claim in the topic is told to the person at the research review.

## Non-Goals

- Changing the topic or the brief a person wrote.
- Showing the list of corrections, or editing it, on the page.

## Acceptance Criteria

- [x] WHEN a person corrects something at the research THEN the correction SHALL reach every later writer.
- [x] WHEN the topic claims something false THEN the researcher SHALL say so and the correction SHALL be kept.
- [x] WHEN there is nothing to correct THEN the carousel SHALL start as before.
- [x] WHEN the last reading fails THEN the round SHALL end as it did without it.
- [x] Tried with a real model.
- [x] WHEN a person forbids something THEN it SHALL win over an earlier correction, also in milder words.
- [x] WHEN the topic is an opinion THEN the carousel SHALL argue it and SHALL NOT conclude the opposite.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/research_corrections_ae0779.feature`

## Implementation Plan

- One more question to the researcher, after the summaries.
- The answer is stored beside the brief, which every step reads.

## Decision Log

- 2026-12-28: a claim that experts dispute is called disputed; no side is chosen.
- 2026-12-28: a failed reading holds nothing up, because a person still reads the research.

## Progress Log

- 2026-12-28: built with tests; then tried with a real model by a second session.
- 2026-12-29: the trial found two corrections that contradicted each other and an opinion argued the wrong way round. Both
  fixed and tried again.

## Files Touched

- `backend/src/rag_backend/agents/prompts/research_judge/v1/settle.yaml`
- `backend/src/rag_backend/application/services/carousel/research_corrections.py`
- `backend/src/rag_backend/application/services/carousel/research_again.py`
- `backend/src/rag_backend/domain/research_corrections.py`

## Test Evidence

- `backend/tests/unit/application/test_research_corrections_ae0779.py`
