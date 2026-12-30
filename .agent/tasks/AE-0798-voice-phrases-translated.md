# AE-0798 — Say the author's own phrases in English in the English text

Status: Dev Complete
Tier: T1
Priority: Medium
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0798-voice-phrases-translated
Created: 2026-12-29
Updated: 2026-12-29

## Goal

The English text of a slide has none of the author's Portuguese phrases. One that stays is translated by the
correction, and named to the owner if it still stays.

## Problem

- A voice that says "minha querida" and "gente" got "Minha querida, those little crystals..." and "Gente, everyone
  talks about..." in English. Two texts of 10,974 stored ones; the same carousel has "my dear" and "Folks" elsewhere.
- The language check of AE-0781 reads a whole text. One Portuguese phrase in an English sentence is not a text in
  the wrong language.

## Scope

- The phrases come from the persona (or the company's profile), not from a fixed list.
- A phrase with a Portuguese word or accent is found wherever it stands. One that could be either language ("gente",
  "real") only where it calls the reader: first word of a sentence, before a comma, with the Portuguese text saying it
  too.
- Quotes, handles, addresses and proper names are not read.
- A warning: asked for once on freshly written slides, named in the editor, never holds a slide.

## Non-Goals

- A new translation prompt. The cases are rare, and a new version changes every personal carousel.
- English that says more than a shortened Portuguese text (see the decision log).

## Acceptance Criteria

- [x] WHEN an English text keeps a phrase of the voice THEN the phrase SHALL be named with its slide and text.
- [x] WHEN slides are freshly written THEN the text SHALL be asked for once, with the phrase in the question.
- [x] WHEN the phrase is a name, a quote, a handle, a dish or English THEN nothing SHALL be named.
- [x] WHEN the owner opens the slides THEN a warning SHALL name the phrase and not hold the slide.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/voice_phrases_translated_ae0798.feature`
- `frontend/tests/features/voice-phrases-translated-ae0798.feature`

## Decision Log

- 2026-12-29: not found on purpose: a phrase of several words without a Portuguese sign ("estudos sugerem"), and
  "gente" in the middle of a sentence.
- 2026-12-29: a borrowed English word of the voice used to call the reader in both languages ("Bro, ...") is named.
- 2026-12-29: the English can say a sentence the Portuguese does not have, because the Portuguese body is cut to its
  limit after the translation. Left for its own ticket: it needs a second translation of the cut texts.

## Files Touched

- `backend/src/rag_backend/domain/voice_phrases.py`, `domain/text_language.py`
- `backend/src/rag_backend/application/services/carousel/`
- `backend/src/rag_backend/modules/slide_editor/application/own_phrases.py`
- `backend/src/rag_backend/api/routes/carousels/slide_editor_phrases.py`
- `frontend/src/modules/slide-editor/`, `frontend/src/i18n/locales/`
- `docs/backend/slide-copy-validators.md`

## Test Evidence

See `.agent/reports/AE-0798.dev-summary.md`.
