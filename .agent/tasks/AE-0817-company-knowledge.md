# AE-0817 — A company's own documents, as sources for its carousels

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full Stack
Owner: Unassigned
Branch: feat/ae-0817-company-knowledge
Created: 2027-01-01
Updated: 2027-01-01

## Goal

The people of a company send, list and remove documents of their own (PDF, TXT, MD). When one of their carousels is researched, the passages about its subject are sources for its texts. No company sees or uses another's, and the owner's are not theirs.

## Problem

Only the personal studio has a knowledge base. A company's carousels know nothing of its own price lists, manuals or policies.

## Scope

- The knowledge page in every company studio, and a switch in the create form.
- A table with the text of each document and the company it belongs to.
- The search in those texts when a carousel is researched, and when a person asks for more research.
- Limits: 20 documents for each company; 5 MB, 200 pages, 200,000 characters and 20 seconds of reading for each document; 10 uploads a minute.
- A document is a source of its own kind. It is never an official one, and it opens no locked rule.

## Non-Goals

- Any change to the personal knowledge base, its search or the chat.
- Scanned documents (reading text out of pictures), Word files and spreadsheets.
- A search by meaning.
- Social accounts.

## Acceptance Criteria

- [x] WHEN a person of a company sends, lists or removes documents THEN only those of that company SHALL be touched, and an id of another company SHALL answer like an unknown one.
- [x] WHEN a carousel of a company is researched THEN its sources SHALL hold text of that company's documents and of nobody else's, whatever the request names.
- [x] WHEN a carousel of the personal studio is researched THEN it SHALL get no document of a company, and no company SHALL get one of the owner's.
- [x] WHEN a document is a source THEN it SHALL say that it is the company's own and not official.
- [x] WHEN an article, a law, a figure or a forbidden claim stands only in a document THEN an insurance carousel SHALL be refused as without the document.
- [x] WHEN a document gives the model orders THEN they SHALL be taken out like those of a web page.
- [x] WHEN a file is not what its name says, too large, too long, locked, broken or without text THEN it SHALL be refused in plain words and nothing SHALL be stored.
- [x] WHEN a document is removed THEN its text SHALL be gone from the store and found no more, and carousels already made SHALL keep their texts.
- [x] WHEN the documents are turned off, or there are none THEN the research SHALL be as before.
- [x] The pages SHALL work at phone width, in the light and the dark look, in Portuguese and English.
- [ ] Live: a company sends a document on the site and a carousel uses it.

## Gherkin Scenarios

- `backend/tests/features/company_knowledge_ae0817.feature`
- `frontend/tests/features/company-knowledge-ae0817.feature`

## Implementation Plan

- The table, the reading of files, the search, the routes, the step in the research, the locks of the insurance rules, the page, the switch.

## Decision Log

- 2027-01-01: the text lies in the studio's own Postgres and is searched there by words. The shared vector store was not used, for these reasons:
  - Separation: every statement names the company, and the server takes it from the signed-in person or from the stored carousel, never from the request. In one shared index, a single forgotten filter shows one company's text to another.
  - Nothing goes to an embedding service, so there is no new cost, key or outside service.
  - A removal is one row, with no second store that could keep a copy.
  - The sets are small: at most 20 documents of 200,000 characters.
  - The price of it: words are compared, not meaning. A passage that only uses other words for the subject is not found.
- 2027-01-01: no decision record, because no service or pattern is new. The table follows `company_rubrics`.
- 2027-01-01: the file is not kept, only its text. So there is no file to serve or to leak.
- 2027-01-01: a PDF is read in a process of its own, with a limit of time and memory and without the settings of the server.
- 2027-01-01: every person of a company may change its documents, as with its rubrics. An administrator who works in the company may too.
- 2027-01-01: at most 12 passages from at most 3 documents go into one research, so that the documents do not push out the web.
- 2027-01-01: whether a carousel uses the documents is stored only when they are turned off.

## Progress Log

- 2027-01-01: built, and looked at in a browser with made-up documents.

## Files Touched

- `backend/src/rag_backend/modules/studio_companies/`: `documents.py`, `domain/passages.py`, `infrastructure/`, `api/document_router.py`
- `backend/src/rag_backend/domain/company_documents.py`, `application/services/carousel/`: the step in the research and the locks
- `backend/src/rag_backend/modules/business_profile/`: the choice in a carousel's stored profile
- `backend/alembic/versions/d7f1b3a9c5e2_company_documents.py`
- `frontend/src/modules/knowledge/`, `frontend/src/app/dashboard/create/company/`

## Test Evidence

- See `.agent/reports/AE-0817.dev-summary.md`.
