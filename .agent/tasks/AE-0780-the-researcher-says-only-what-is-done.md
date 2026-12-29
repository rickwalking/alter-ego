# AE-0780 — The researcher says only what is done

Status: Review
Tier: T2
Priority: Medium
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0779-corrections-hold
Created: 2026-12-28
Updated: 2026-12-28

## Goal

After a round of research a person reads what is there now and what is still missing.

## Problem

Zaya always said "Fiz na pesquisa o que você pediu." once a source came or went, also when the dates and addresses that
were asked for were not there.

## Scope

- The answer compares the wish with the research as it is now and names what is missing.
- When only a part is there, the outcome says so.
- The fixed sentence, used when there is no own answer, no longer promises that everything was done.

## Non-Goals

- The answers of the other agents.

## Acceptance Criteria

- [x] WHEN only a part of a wish is in the research THEN the answer SHALL say which part is missing.
- [x] WHEN nothing changed THEN the answer SHALL say why, when the researcher knows.
- [x] WHEN there is no own answer THEN the sentence SHALL claim only that the research was updated.
- [x] Tried with a real model.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/research_corrections_ae0779.feature`

## Implementation Plan

- The last reading of AE-0779 also says how much of the wish is met.

## Decision Log

- 2026-12-28: one branch with AE-0779, because both need the same reading of the finished research.

## Progress Log

- 2026-12-28: built with tests; then tried with a real model by a second session.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/research_again.py`
- `frontend/src/i18n/locales/pt.json`
- `frontend/src/i18n/locales/en.json`

## Test Evidence

- `backend/tests/unit/application/test_research_corrections_ae0779.py`
