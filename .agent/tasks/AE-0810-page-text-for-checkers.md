# AE-0810 — The checkers see the same source text as the plan

Status: In Development
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0810-page-text-for-checkers
Created: 2026-12-30
Updated: 2026-12-30

## Goal

A true detail of a page stays in the texts when the check reads them.

## Problem

The plan of a carousel is made from the text of its web pages. Whoever checks the texts got only the summary and the
points of each page, so a detail that is in the page and not in the summary looked invented and was taken out.

## Scope

- The research judge (`settle`), the check of the fresh texts and the change a person asks for read the stored texts of
  the sources next to the facts.
- Facts and pages share the limit of 120,000 characters. The facts come first and are never pushed out. The pages share
  what is left: a short one stays whole, a longer one is cut at a whole word and says that it goes on. The cut is logged
  and told, as in AE-0809.
- Every page is data of its own, cleaned and delimited like the facts, under its number and its site.

## Non-Goals

- The limit of one web page when it is read (`RESEARCH_TEXT_MAX_CHARS`).
- The plan, the writer and the summaries.

## Acceptance Criteria

- [ ] WHEN a source has text THEN the three readers SHALL get it under its number and its site.
- [ ] WHEN facts and pages pass the limit THEN the facts SHALL stay whole, and the cut SHALL be logged and told.
- [ ] An instruction inside a page SHALL change nothing.
- [ ] A correction SHALL win over a page.
- [ ] Invented memories, numbers and studies SHALL still be taken out, also when a page tells a memory.
- [ ] Measured before and after on stored carousels.

## Gherkin Scenarios

- `backend/tests/features/page_text_for_checkers_ae0810.feature`

## Dependencies

- Blocked by: AE-0809

## Progress Log

- 2026-12-30: ticket and scenarios written.
