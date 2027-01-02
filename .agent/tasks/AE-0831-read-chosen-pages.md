# AE-0831 — The writers of a company get the relevant parts of every chosen page

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Backend
Owner: Unassigned
Branch: fix/ae-0831-read-chosen-pages
Created: 2027-01-02
Updated: 2027-01-02

## Goal

The slides of a company rest on what the chosen pages say, and none of them is filler.

## Problem

Only the pages of public bodies were opened. Of a newspaper or an article, the writers had the two lines of the search
result. A carousel about the first insurance of a country repeated one year on eight slides, never named the insurer, and
filled up with "this does not mark the first insurance".

Two causes were found:

- The page was not opened, although it was chosen.
- Some chosen pages cannot be read at all. In that carousel none of the three opened: one refuses robots, one is gone, one
  does not connect. Opening them alone would have changed nothing there.

## Scope

- Every chosen page that is not from a seller of the same thing is opened, and its best parts about the topic go to the
  writers after the two lines of the search.
- Up to five candidates are opened and the best three kept. One with its text goes before one without it. Whoever makes
  the rule stays first and sellers last.
- `studio/v3` tells the planner never to repeat a sentence of a source, and that no slide exists only to say what the
  subject is not.

## Non-Goals

- Studios that speak as a person, and the personal studio: their pages and prompts stay as they were.
- Fewer slides, or one more search, when the pages that open hold too little.
- Getting around sites that refuse robots.

## Acceptance Criteria

- [x] WHEN a page that is not from a seller is chosen THEN its parts about the topic SHALL reach the writers.
- [x] WHEN a page is from a seller THEN it SHALL not be opened.
- [x] WHEN a page does not open THEN one that does SHALL go before it, and it SHALL keep its two lines when it stays.
- [x] WHEN a page is read THEN orders in it SHALL be taken out, inside addresses SHALL stay closed and its size SHALL be limited.
- [x] WHEN a company's slides are planned THEN the planner SHALL be told to use its own words and to write no filler.
- [x] WHEN the studio speaks as a person THEN its prompts and pages SHALL stay as they were.

## QA Checklist

- [x] Unit tests cover every scenario
- [x] What the writers receive, before and after, for four topics
- [ ] Mutation: CI only

## Decision Log

- 2027-01-02: no extra search and no model call. The candidates were found and judged already.
- 2027-01-02: the deck has 7 or 8 slides, chosen when the carousel is created, and each place has its role. Fewer slides
  for thin sources changes the contract, the roles and the designs, so it is not done here.

## Files

- `backend/src/rag_backend/application/services/carousel/research_reading.py`
- `backend/src/rag_backend/agents/prompts/studio/v3/outline.yaml`
- `backend/tests/features/read_chosen_pages_ae0831.feature`
