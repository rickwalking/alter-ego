# AE-0732 — Ask first the search engine that answers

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

An automatic carousel does not stop for a lack of sources that a search can find.

## Problem

On 2026-12-27 a new carousel stopped with too few sources: its search gave no page at all. From the live server, the same query failed and then gave ten pages. Asked alone, four times each: Yandex gave ten pages every time in under a second, Mojeek timed out after five seconds every time, Brave gave ten rows once, all with broken links, and the other three gave nothing. The library asks two engines at a time in a random order and gives up when the time they share runs out, so Mojeek can end the search before Yandex is asked.

## Scope

- The topic search asks Yandex first and the others only when it has no page.
- A row without a full web address is left out.

## Non-Goals

- The minimum of three sources and the relevance filter.
- Asking for more research from the page, which does not search again today.

## Acceptance Criteria

- [x] WHEN the first engine has pages THE search SHALL return them and ask no other.
- [x] WHEN the first engine fails or has no page THE search SHALL ask the others.
- [x] WHEN a row has no full web address THE search SHALL leave it out.

## Gherkin Scenarios

- `backend/tests/features/search_answers_ae0732.feature`

## Progress Log

- 2026-12-27: found while recording the demonstration on the live site.
- 2026-12-27: full local run done; pull request opened.
