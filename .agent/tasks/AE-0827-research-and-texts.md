# AE-0827 — Research, openings and photos that fit a Brazilian company

Status: In Development
Tier: T1
Priority: Medium
Type: Bugfix
Area: Full stack
Owner: Unassigned
Branch: fix/ae-0827-research-and-texts
Created: 2027-01-01
Updated: 2027-01-02

## Goal

A company that writes for Brazil gets sources for Brazil, openings it can save, one list of points in two languages, and
photos of what it typed.

## Problem

Found by an adversarial test of the studio, and repeated from the code and the stored test carousels:

- One of seven first researches brought two pages from the USA. The prompt of the researcher asks for at least one search in
  English, and the search library searches from the USA unless it is told otherwise.
- Four of seven plans chose a first title of 11 words or more than 60 characters, which the page then refuses to save.
- A point belongs to both languages, but nothing says so. A person who added it in Portuguese and then pressed "Add a
  point" in English got a second one.
- On the page in English, "casa" and "família" were searched as English words: a town called Casa, the Sagrada Família. On
  the page in Portuguese, half of the first photos were the same.

## Scope

- The researcher is told the country and the language of a company's readers.
- A query in Portuguese is searched from Brazil.
- Only openings within the limits of a hook are offered; when too few fit, the model shortens them.
- "Add a point" opens a point that waits for its text in the language shown.
- A Portuguese word is recognised on a page in English, and photos of the thing come before those of namesakes.

## Non-Goals

- The prompts of the personal studio: it writes about the world and keeps sources from anywhere.
- Summaries of sources in English: pull request 507 (AE-0789) asks for them in Brazilian Portuguese.
- A point said twice after a change asked of the writer: its prompt is being changed in AE-0826.
- A country of its own in the company profile: it follows from the first language of the profile.

## Acceptance Criteria

- [x] WHEN a company's sources are judged or searched for THEN the researcher SHALL be told the country and the language of its readers.
- [x] WHEN a second search brings more pages than the research takes THEN pages in English SHALL come last for a company.
- [x] WHEN the carousel is of the personal studio THEN its prompts SHALL stay as released.
- [x] WHEN openings are offered THEN each SHALL have at most 10 words and 60 characters.
- [x] WHEN a point has no text in the language shown THEN "Add a point" SHALL open it instead of adding another.
- [x] WHEN a Portuguese word is typed on a page in English THEN the photo libraries SHALL be asked for its English.
- [x] WHEN photos of a thing are looked for THEN those found with its English word SHALL come first; a name SHALL keep both in turn.
- [x] WHEN all libraries are searched at once THEN a library of one field (NASA, Cleveland) SHALL come among the first only with a photo whose title or keyword is the subject; its others SHALL come after the general libraries. Chosen by hand, it SHALL show all it found.
- [x] WHEN all libraries are searched at once THEN photos with only the Portuguese word SHALL come after those found with a good English word.
- [x] WHEN a Portuguese word has only a list of meanings THEN the English word that two of them share SHALL be used.

## Gherkin Scenarios

- `backend/tests/features/research_and_texts_ae0827.feature`
- `frontend/tests/features/slide-points-ae0759.feature`: "A point that waits for its other language"

## Implementation Plan

- New prompt versions `research_judge/v4` and `carousel_hook/v1`; the released ones stay as they are.
- No migration.

## Decision Log

- 2027-01-01: Wikipedia tells whether a word is Portuguese. It keeps an English word only as a list of namesakes, if at all.
- 2027-01-01: pages in English come last and are not thrown away: a topic may be about another country.
- 2027-01-02: what a photo says it shows decides its place, never a list of subjects. Photos of one numbered series beyond the second, and concepts of an artist, come later in the mixed view; nothing is hidden.
- 2027-01-01: too long openings go back to the model at most twice; then the plan keeps its own first title.

## Progress Log

- 2027-01-01: faults repeated, scenarios and tests written, built.

## Files Touched

See the pull request.

## Test Evidence

- `backend/tests/unit/application/test_research_home_ae0827.py`
- `backend/tests/unit/agents/test_hooks_and_home_ae0827.py`
- `backend/tests/unit/modules/slide_editor/test_photo_words_ae0827.py`
- `backend/tests/unit/modules/slide_editor/test_photo_order_ae0827.py`
- `frontend/src/modules/slide-editor/slide-points.test.tsx`
