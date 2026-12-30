# AE-0784 — Modes and styles in every studio

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Branch: feat/ae-0784-modes-and-styles-in-every-studio
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Every studio offers the content modes, personas and styles that make sense for it, and the chosen ones reach the generated carousel, not only the form.

## Problem

- The personal studio offers only the news and the two point of view modes. Its profile lists no other, its form has a fixed list, and its prompt pack has no text for `educational`. The modes `story` and `curiosities` did not exist anywhere.
- A company's form has no persona and no style choice.
- A mode that cites sources, started without one, shows the code `outline_sources_required`.

## What is deliberate and stays

- **One persona per company.** The profile decides the voice (ADR-0032, AE-0657), and personas have no company of their own, so they are not offered in one (ADR-0033, AE-0685). Two personas in one company would need a new column.
- **One look per company.** The profile decides the template and its colors (ADR-0032). The company template draws its own objects, so a theme or an image style would never reach the slides. The form now says so.
- **No story and no point of view for companies.** Their profiles have an institutional voice, without lived experience or testimonials.

## Scope

- Personal studio: `educational`, `story` and `curiosities`, with the persona, theme, image style and rubric it already offers.
- Company studios: `curiosities`.
- Contracts `story_v1` and `curiosities_v1`, on the slide types that already exist. No new visual design.
- Prompt packs `personal/v1` and `business/v5`. Released packs are unchanged.
- A clear message when a mode needs a source and has none.

## Non-Goals

- New slide designs. A persona or style choice for companies.

## Acceptance Criteria

- [x] The personal form offers six modes, each says what it needs, in PT and EN.
- [x] The mode, the persona, the theme and the image style are stored and used by the prompts and the slide contract.
- [x] Educational and curiosities slides name their source; without one the carousel does not start and the page says why.
- [x] The slides show the source, and its name can be edited like the other texts.
- [x] A story can be told from the brief alone, and its prompts forbid invented memories, feelings and dates.
- [x] A company gets curiosities, and a story is refused.
- [x] Existing carousels keep their contract, pack and texts.

## Gherkin Scenarios

`backend/tests/features/studio_modes_ae0784.feature` and `frontend/tests/features/studio-modes-ae0784.feature`.

## Affected Areas

- Backend: content modes, contracts, prompt packs, profiles.
- Frontend: create forms, workflow start error.
- Database: none (no new column).
- Prompts/LLM: new packs only.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Test Evidence

Details, commits and gate lines: `.agent/reports/AE-0784.dev-summary.md`.

- Every backend and frontend gate except mutation passed locally, run one by one over three commits, not in one full capture.
- Mutation ran only in CI, on `98c79bb14`, where all 30 checks passed.
- A first trial with a real writer ran all three modes. Its five faults are corrected in `643a579dd`; that version was tested with fake models only.

## Decision Log

- `PromptScope.pack` stays `legacy` for the personal studio, because it also decides the voice and the LinkedIn posts. `mode_pack` picks the texts of the added modes.
- `recap` is a role of its own: `save` asks for actions, and a curiosities deck ends with facts.
- In the added modes the persona gives the words and the mode the structure, so they have a voice guide of their own.
- In the added modes a slide under the voice limit is rewritten up to three times before a person sees it. A new text stays only if it scores higher and keeps the names and numbers.
- A person may change how a source is called in the personal template. The checked source of a company is not offered as a text.

## Blockers

None.
