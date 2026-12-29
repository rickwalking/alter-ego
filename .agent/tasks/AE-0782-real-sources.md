# AE-0782 — A source a carousel shows is a real one

Status: Dev Complete
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0781-equal-languages-and-sources
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A source shown on a slide, in the caption or in the blog has its publisher or author, date and address where they are
known. Text the owner typed is not a source. An unknown fact is left out.

## Problem

- Slides said "Fonte: conteúdo fornecido" with the date of the day.
- The writer got no source at all, only the slide's title and points; the outline got the texts without where they came
  from. Asked for a source, the model made one up.
- Reading a page the owner gave replaced its address with its text, so the address was lost.
- Nobody read who published a page, who wrote it or when.

## Scope

- The address stays, and publisher, author and day are read from the page's own data through the checked fetch.
- The writer gets the pages it may name; the outline gets each text under its page, or as the author's own text.
- Code reads each source line of the slides, the translation and the caption again: known pages are written with their
  facts, a name the given texts mention stays, everything else goes.
- The research page shows publisher, author, date and a link. The blog writer gets the whole reference.

## Non-Goals

- A new database column: the facts are kept with the sources in the workflow's state.
- Reading the day from a page's visible text.
- Company carousels: their contract cites by id.
- Rewriting finished carousels.

## Acceptance Criteria

- [x] WHEN the owner gives an address THEN the source SHALL keep it beside the text.
- [x] WHEN a page states publisher, author or day THEN they SHALL be kept; what it does not state SHALL stay unknown.
- [x] WHEN a page cannot be read THEN the research SHALL go on.
- [x] WHEN a slide names a known page THEN the line SHALL have what is known of it.
- [x] WHEN a line names typed text, or a date nobody gave THEN that part SHALL be taken out.
- [x] WHEN a date, author or source is unknown THEN slides, caption and blog SHALL not say so; prose about it SHALL stay.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/real_sources_ae0782.feature`
- `frontend/tests/features/real-sources-ae0782.feature`

## Decision Log

- 2026-12-28: a slide gives publisher or author, date and site; the caption and the blog the whole address.
- 2026-12-28: two pages of one site that the text does not tell apart are named without a date.
- 2026-12-28: later rewording in the editor is a person's text and is not changed.

## Files Touched

- `backend/src/rag_backend/domain/source_reference.py`, `page_details.py`, `source_lines.py`, `unknown_facts.py`
- `backend/src/rag_backend/agents/`, `backend/src/rag_backend/application/services/`
- `frontend/src/app/dashboard/create/workspace/phase-review/`
- `docs/backend/slide-copy-validators.md`

## Test Evidence

See `.agent/reports/AE-0782.dev-summary.md`.
