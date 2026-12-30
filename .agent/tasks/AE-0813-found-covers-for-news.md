# AE-0813 — News carousels of the autopilot get a found picture on the cover

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0813-found-covers
Created: 2026-12-30
Updated: 2026-12-30

## Goal

A carousel about news shows what the news is about on its cover: a real photo with its credit, never a generated person.

## Problem

- Every autopilot run puts the creator's photo or a generated picture of a person on slide 1, also for a new AI model.
- Free libraries now answer one search (AE-0812), but their first photo fits in only 5 of 15 subjects.

## Scope

- A topic may carry `cover_search` with one to four keyword sets in Portuguese and English.
- `news_analysis` and `pov_news` always get a found cover, also without that field. Any other mode only with it.
- Order: the screenshot of the source, a photo of a free library, a designed cover without a person.
- A model looks at the photos and strict rules decide. "None fits" is a normal answer.
- The review on Telegram shows the cover, its credit and the note on rights, with buttons to change it.
- Routine v4 for the GrokBot.

## Non-Goals

- Carousels that people create themselves.
- New providers, keys or settings.
- Choosing a found cover on the dashboard: the editor already searches the same libraries (AE-0812).

## Acceptance Criteria

- [ ] WHEN a topic carries `cover_search` THEN it SHALL be stored with the topic, and a URL or an empty word SHALL reject that topic only.
- [ ] WHEN an old client sends no `cover_search` THEN its topics SHALL be accepted as before.
- [ ] WHEN the topic is news THEN slide 1 SHALL be a screenshot, a found photo or a designed cover, also without `cover_search`.
- [ ] WHEN the topic is an opinion without `cover_search` THEN slide 1 SHALL stay the person's photo.
- [ ] WHEN a run gets a found cover THEN no cover generation SHALL start, and no saved cover or slide-1 photo SHALL be needed.
- [ ] WHEN no photo passes the rules, or the model or a library fails THEN the run SHALL go on with the designed cover.
- [ ] WHEN a photo shows a person who can be recognised THEN it SHALL be refused, unless the news names that person and nobody else can be recognised.
- [ ] WHEN the model did not see the pictures THEN its answer SHALL be dropped.
- [ ] WHEN a photo is taken THEN its licence SHALL be read again, and its credit SHALL be on slide 1 in both languages.
- [ ] WHEN the review is sent THEN it SHALL name the cover, its credit and page; for a company it SHALL carry the note on rights.
- [ ] WHEN the owner taps "outra foto", "capa desenhada" or "minha foto" THEN slide 1 SHALL change and a new review SHALL be sent.
- [ ] WHEN there is no other photo, or the person has none THEN that button SHALL not be there.
- [ ] WHEN the autopilot searches THEN Pixabay SHALL never be asked, and Openverse at most once for a run.

## Gherkin Scenarios

- `backend/tests/features/found_covers_ae0813.feature`

## Implementation Plan

- See [ADR-043](../../docs/decisions/0043-found-covers-for-news.md).

## Decision Log

- No new column. The wish, the photos that fit and the owner's choice are in a new table, which production creates by itself.

## Progress Log

- 2026-12-30: contract, rules and search written.

## Files Touched

- `backend/src/rag_backend/modules/autopilot/`

## Test Evidence

- `backend/tests/unit/modules/autopilot/test_found_cover_rules_ae0813.py`
