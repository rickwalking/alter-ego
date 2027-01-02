# AE-0829 — Official and neutral sources before competitors

Status: In Development
Tier: T1
Priority: High
Type: Bugfix
Area: Backend
Owner: Unassigned
Branch: fix/ae-0829-official-sources
Created: 2027-01-02
Updated: 2027-01-02

## Goal

The slides of a company rest on the law, public bodies, official counts and the press, and never send a reader to another
seller of the same thing.

## Problem

In a test with an invented insurance broker, most slides named other brokers as their source. Repeated from the stored
test carousels (at least 21 of 30 first pages were from companies that sell insurance) and from the code:

- The first search keeps its first three pages, in the order of the search engine. Sellers write for search engines, so
  they come first. The other seven pages were thrown away before anybody read them.
- The judge was only asked whether a page is about the topic. A seller's page is, so three of them counted as enough, and
  the searches the judge proposes, which would have found the law, were never made.
- Nobody was told what the company sells, so nobody could tell a competitor from a newspaper.
- The name on a slide follows from the pages: the writer names whoever published the page it got.

## Scope

- The judge of a company's research is told what the company does, from its profile, and says who publishes each page.
- It reads all ten pages of a search instead of three. The best three are kept: whoever makes the rule, neutral voices,
  others, and sellers of the same thing last.
- More is searched only when fewer than three sound pages are there, or when a law or a public body decides the topic and
  none of their pages is.
- A chosen page of whoever makes the rule is opened, and its parts about the topic are given to the writers.
- A slide that still rests on a seller's page says "Material de uma empresa do setor", without the name.

## Non-Goals

- A list of sectors, sellers or trusted sites: nothing to keep up, and no company needs code.
- Studios that speak as a person, and personal and story carousels.
- Sources a person gives for a carousel: that is their choice and it is shown as it is.
- A mark on the research page that says which sources are from sellers.

## Acceptance Criteria

- [x] WHEN a company's sources are judged THEN the judge SHALL be told what the company does and SHALL say who publishes each page.
- [x] WHEN more pages are about the topic than are kept THEN whoever makes the rule SHALL come first and sellers of the same thing last.
- [x] WHEN a law or a public body decides the topic and none of their pages was found THEN the research SHALL search for it.
- [x] WHEN three sound pages were found THEN nothing more SHALL be searched.
- [x] WHEN a slide rests on a seller's page THEN it SHALL say so without the name, and the writers SHALL not read the name.
- [x] WHEN a slide needs a source THEN the rule that asks for one SHALL hold as before.
- [x] WHEN the carousel is personal or a story THEN its searches, prompts and pages SHALL stay as they were.

## QA Checklist

- [x] Unit tests cover every scenario
- [x] Real searches before and after for four topics
- [ ] Mutation: CI only

## Decision Log

- 2027-01-02: a seller's page fills a place only when nothing better does. Its slide keeps a source, because a rule without
  one is refused, and the source is described truthfully instead of named.
- 2027-01-02: a claim is moved to the law only by finding and reading the law's own page. The name of a law on a seller's
  page is a hint for the next search, never a source.
- 2027-01-02: a law is read whole, as its cut text lost the articles that matter, and pages that do not say their charset
  are read as Windows-1252 when they are not UTF-8: the official law site is one.
- 2027-01-02: the parts of a law are found by words, those of the topic and of all pages found. That costs no model call and
  can miss an article that uses quite other words.
- 2027-01-02: released prompts stay frozen; `research_judge/v5` has the new judge.

## Files

- `backend/src/rag_backend/application/services/carousel/research_standing.py`
- `backend/src/rag_backend/application/services/carousel/research_reading.py`
- `backend/src/rag_backend/domain/source_standing.py`
- `backend/tests/features/official_sources_ae0829.feature`
