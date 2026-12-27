# AE-0726 — Stop asking the search engine that answers with unrelated pages

Status: Done
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0726-search-engines
Created: 2026-12-26
Updated: 2026-12-27

## Goal

An automatic carousel does not stop for a lack of sources that a search can find.

## Problem

On 2026-12-26 a run stopped with `research_sources_insufficient`: it had two sources and needed three. Its web search for a topic about renting a Mac Studio gave ten pages about a baseball team, all rejected as off topic. The search library picks among seven engines at random. Asked one by one from the live server, Yahoo gave ten unrelated pages (a login page first) or none, Yandex gave ten pages of which nine and ten were usable, and the other five gave none. From another address Yahoo gives good pages, so it is how it answers this server.

## Scope

- The topic search names the engines it may ask, without Yahoo.

## Non-Goals

- The minimum of three sources and the relevance filter.
- The search for posts on X, which has its own filter by address.
- A second search with a shorter query.

## Acceptance Criteria

- [x] WHEN a topic is searched THE search SHALL NOT ask Yahoo.
- [x] WHEN the engines are named THE search library SHALL know every one, because an unknown name makes it use them all.

## Gherkin Scenarios

- `backend/tests/features/search_engines_ae0726.feature`

## Progress Log

- 2026-12-26: measured from the live server; four searches without Yahoo gave 9, 10, 9 and 10 usable pages.

## Final Summary

Merged in #453 on 2026-12-26 (UTC) and live on production. On production, four searches found 5 to 10 usable pages out of 10 each.
