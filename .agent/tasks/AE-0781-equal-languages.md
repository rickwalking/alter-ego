# AE-0781 — Both languages of a carousel say the same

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

When a carousel reaches the owner, each text a slide shows exists in Portuguese and in English, is in its language and
says the same. A gap is repaired once; what is left is named.

## Problem

- The contracts declare `translation_missing`, but no code reported it. A body the translator left empty passed when the
  slide had three points.
- Only heading, body and TL;DR were compared with the Portuguese. A copied point title passed.
- Portuguese titles written in English passed: the language check needs two words of a short list.
- Nothing noticed other figures, a question asked only once, or half of a text dropped.
- The text repair ran only when something already held the slides.

## Scope

- A missing text holds the slide. A copied text holds it when its words are Portuguese for sure, else it is a warning.
- A text written in the other column's language holds the slide, in both directions.
- Other figures, a question only once and a much shorter text are warnings, asked for once on freshly written slides.
- The page says what differs.

## Non-Goals

- Asking a model whether two texts mean the same.
- Rewriting carousels that are already finished.

## Acceptance Criteria

- [x] WHEN one language lacks a text the other has THEN the slide SHALL be held and the text named.
- [x] WHEN a point is the Portuguese text copied THEN it SHALL be named; a name SHALL not.
- [x] WHEN a text is in the wrong language THEN it SHALL be held and repaired; names and shared terms SHALL not.
- [x] WHEN texts differ in figures, questions or size THEN each SHALL be asked for once, and named if it stays.
- [x] WHEN a figure has a scale (mil, milhão, thousand, k, M, bi) THEN it SHALL be compared by its value.
- [x] WHEN a repair would hold a slide that nothing held THEN the slide SHALL stay as it was.
- [x] WHEN a carousel is only in Portuguese THEN no translation SHALL be missed.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/equal_languages_ae0781.feature`

## Decision Log

- 2026-12-28: an empty English body beside English cards was accepted before (AE-0699). It is named now, because the
  Portuguese slide shows that body. It is still never filled with Portuguese.
- 2026-12-28: a difference in meaning with the same figures and size is not detected.
- 2026-12-28: a short title is only called the wrong language on two signs, one of them a pronoun, verb or link. This
  misses about half of the short titles, and gave no false alarm on 1,114 real texts.

## Files Touched

- `backend/src/rag_backend/domain/language_parity.py`
- `backend/src/rag_backend/application/services/carousel/`
- `backend/src/rag_backend/modules/slide_editor/application/checks.py`
- `frontend/src/modules/editorial/workspace/constants.ts`, `frontend/src/i18n/locales/`
- `docs/backend/slide-copy-validators.md`

## Test Evidence

See `.agent/reports/AE-0781.dev-summary.md`.
