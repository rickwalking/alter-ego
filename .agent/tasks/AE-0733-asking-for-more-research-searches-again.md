# AE-0733 — Asking for more research searches again

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0732-search-answers
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person whose carousel stopped for a lack of sources can go on from the page.

## Problem

When the research finds too few sources the page says to approve it or to ask for more. Asking for more ran for 222 ms on the live site and brought back the same research: the search and the summary only run when a carousel starts.

## Scope

- A revision of the research searches the topic and what the person asked for, adds the new pages and writes the findings again.

## Non-Goals

- Adding source links after the start.
- A second summary when the search finds nothing new.

## Acceptance Criteria

- [x] WHEN a person asks for more research THE new pages SHALL join the sources and the findings SHALL be written again.
- [x] WHEN a page is already a source THE search SHALL not add it twice.
- [x] WHEN the decision is not a revision of the research THE web SHALL not be searched.
- [x] WHEN a company allows only some sites THE new search SHALL keep to them.

## Gherkin Scenarios

- `backend/tests/features/research_again_ae0733.feature`

## Progress Log

- 2026-12-27: found while recording the demonstration on the live site.
- 2026-12-27: full local run done; added to the pull request of AE-0732.
