# AE-0825 — A company's slides: its accent, its sources, its dates

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Backend
Owner: Unassigned
Branch: fix/ae-0825-looks-and-sources
Created: 2027-01-01
Updated: 2027-01-02

## Goal

The slides of an invited company show the two colours it chose, say where the facts of a news carousel are from, and give a day the same way on every English slide.

## Problem

An adversarial test of the studio as an invited company found:

- The wall of numbers draws the accent darker than it was given, and the film hardly shows it.
- A news carousel has no source on any slide, although the studio says that every claim carries one. The news prompt never asks for it.
- The cover names another company as the source of a fact that slide 3 gives too.
- Two English slides write the same day as 11/12/2025 and as 12/11/2025.
- The company's own design draws an empty label with the printed word "nome", and "para" twice.

## Scope

- The wall of numbers and the film use the accent as the company gave it, wherever a text can be read.
- A new carousel of a company stores the edition of the designs. One without it keeps the earlier look.
- A news plan names the source of its facts where the profile asks for a source per claim.
- A cover does not repeat a source that another slide names.
- English dates in figures are written with the month as a word.
- Empty labels are not drawn, and "para" is printed once.

## Non-Goals

- The research and its key points (PR #507 has them written in Portuguese).
- The look of the personal studio, and of carousels that exist already.
- Handwritten labels on the drawn objects, which the editor cannot change yet.

## Acceptance Criteria

- [x] WHEN a new carousel of an invited company is drawn as a wall of numbers or a film THEN the loud colour SHALL be the accent its profile holds, and every text SHALL be readable.
- [x] WHEN a carousel was made before this change THEN its slides SHALL look as they did.
- [x] WHEN a news carousel of a profile with a source per claim is planned from sources THEN the news slide SHALL name one of them.
- [x] IF there is no source to name THEN the plan SHALL be made as before.
- [x] WHEN another slide names the source of the cover THEN the cover SHALL name none.
- [x] WHEN an English text is translated or repaired THEN a date in figures SHALL be written with the month as a word, as the day the Portuguese text gives.
- [x] WHEN a label of a drawn object has no text THEN it SHALL not be drawn.

## Gherkin Scenarios

- `backend/tests/features/company_looks_and_sources_ae0825.feature`

## Implementation Plan

- One optional field on the stored profile tells the edition of the designs, so no column and no migration is needed.
- One new prompt is added after the outline prompt; the released prompts stay as they are.

## Decision Log

- 2027-01-01: the edition is stored with the carousel and not worked out from a date: drafts and approved carousels that exist both keep their look.
- 2027-01-01: a date that no Portuguese text explains stays as it is, because a guess could change a fact.
- 2027-01-01: where no source can be cited, a news carousel still starts, as before.

## Progress Log

- 2027-01-01: every reported fault was reproduced first; the sources in English are fixed by PR #507.
- 2027-01-02: built.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/families/` (brand, `parede_de_numeros`, `legenda_de_filme`)
- `backend/src/rag_backend/application/services/carousel_template/etiqueta/`
- `backend/src/rag_backend/modules/business_profile/`
- `backend/src/rag_backend/application/services/carousel/` (outline by mode, translation, repairs)
- `backend/src/rag_backend/agents/cited_outline.py`, `backend/src/rag_backend/agents/outline_agent.py`, `backend/src/rag_backend/agents/prompts/carousel_news_sources/`
- `backend/src/rag_backend/domain/english_dates.py`, `backend/src/rag_backend/domain/citations.py`
- `docs/guides/slide-design-families.md`

## Test Evidence

- See `.agent/reports/AE-0825.dev-summary.md`.
