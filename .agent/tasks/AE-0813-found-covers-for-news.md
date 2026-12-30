# AE-0813 — News carousels of the autopilot get a found picture on the cover

Status: Dev Complete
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

- [x] WHEN a topic carries `cover_search` THEN it SHALL be stored with the topic, and a URL or an empty word SHALL reject that topic only.
- [x] WHEN an old client sends no `cover_search` THEN its topics SHALL be accepted as before.
- [x] WHEN the topic is news THEN slide 1 SHALL be a screenshot, a found photo or a designed cover, also without `cover_search`.
- [x] WHEN the topic is an opinion without `cover_search` THEN slide 1 SHALL stay the person's photo.
- [x] WHEN a run gets a found cover THEN no cover generation SHALL start, and no saved cover or slide-1 photo SHALL be needed.
- [x] WHEN no photo passes the rules, or the model or a library fails THEN the run SHALL go on with the designed cover.
- [x] WHEN a photo shows a person who can be recognised THEN it SHALL be refused, unless the news names that person and nobody else can be recognised.
- [x] WHEN the model did not see the pictures THEN its answer SHALL be dropped.
- [x] WHEN a photo is taken THEN its licence SHALL be read again, and its credit SHALL be on slide 1 in both languages.
- [x] WHEN the review is sent THEN it SHALL name the cover, its credit and page; for a company it SHALL carry the note on rights.
- [x] WHEN the owner taps "outra foto", "capa desenhada" or "minha foto" THEN slide 1 SHALL change and a new review SHALL be sent.
- [x] WHEN there is no other photo, or the person has none THEN that button SHALL not be there.
- [x] WHEN the autopilot searches THEN Pixabay SHALL never be asked, and Openverse at most once for a run.

## Gherkin Scenarios

- `backend/tests/features/found_covers_ae0813.feature`

## Implementation Plan

- See [ADR-043](../../docs/decisions/0043-found-covers-for-news.md).

## Decision Log

- No new column. The wish, the photos that fit and the owner's choice are in a new table, which production creates by itself.

- The model describes a photo and counts the faces; the code decides. In a first measurement the model called a photo of a
  person of the news "named" although another person sat beside them.
- No second question when the model misses the sign with the number or fails: the run takes the designed cover.

## Measurement

26 real AI news topics from feeds of December 2026, searched live on 2026-12-30 with the code and prompts of this ticket.
First choice of each topic, judged by eye. The prompt was improved on the same topics, so new ones may do worse.

| Searches | Right | Acceptable | Wrong | None (designed cover) |
|---|---|---|---|---|
| Words as routine v4 asks for (written by the developer) | 14 | 4 | 1 | 7 |
| Words the model writes (v3, or the bot forgets) | 8 | 3 | 0 | 15 |

- The wrong one: a keyboard with Greek letters for news on a desktop app.
- The model was `k3.2-flash` of a local Kimi plan, not the model of production. The production model has not been tried.
- Only Commons answered: Openverse had no searches left without credentials, Pexels has no key.
- The rule "not one of the last 30 covers" was not part of it, so the same photo of Google came for several topics.
- In the second row three looks were dropped because the model missed the sign and one question failed.
- For a topic: about 2 questions, 5,500 tokens in, 1,100 out, 18 small photos, 16 to 23 seconds, 56 at most.

## Progress Log

- 2026-12-30: contract, rules and search written.
- 2026-12-30: review on Telegram, routine v4, drawn covers looked at in both languages.
- 2026-12-30: a named person must be alone; joined with main after AE-0812.

## Files Touched

- `backend/src/rag_backend/modules/autopilot/` (contract, finder, store, review, actions)
- `backend/src/rag_backend/modules/editorial/infrastructure/found_cover.py`
- `backend/src/rag_backend/application/services/carousel_template/` (credit and designed cover on slide 1)
- `backend/src/rag_backend/modules/slide_editor/` (Commons photos are also described by their categories)
- `backend/src/rag_backend/agents/prompts/found_cover/v1/`
- `backend/alembic/versions/a3d5c7e9f1b2_autopilot_found_covers.py`
- `ops/grokbot/grok-bot/v4/`
- `docs/architecture/grokbot-found-covers.md`

## Test Evidence

- `backend/tests/unit/modules/autopilot/test_found_cover_rules_ae0813.py`
- `backend/tests/unit/modules/autopilot/test_found_cover_search_ae0813.py`
- `backend/tests/unit/modules/autopilot/test_found_cover_review_ae0813.py`
- `backend/tests/unit/modules/autopilot/test_found_covers_ae0813.py`
- `backend/tests/unit/application/test_found_cover_slide_ae0813.py`
- `backend/tests/integration/test_found_covers_ae0813.py`
- `backend/tests/integration/test_found_covers_migration_ae0813.py`
- [Dev summary](../reports/AE-0813.dev-summary.md)
