# AE-0801 — Somebody who is invited sets up a studio of their own

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Branch: feat/ae-0801-companies-from-the-studio
Created: 2026-12-29
Updated: 2026-12-29

## Goal

The owner invites a person, who answers a few questions and has a studio, without code and without a deploy.

## Problem

A company needed files in the code, an entry in the settings and a deploy.

## Scope

- Invitations with a link that works once and for 7 days, that can be replaced and taken back.
- A company stored as its answers, and a profile that is built from them.
- A prompt pack that takes its subject from the profile.

## Non-Goals

- Sending the link: the owner does.
- Publishing for companies.
- Trades with rules of their own, such as insurance: they keep a reviewed profile.

## Acceptance Criteria

- [x] WHEN the owner invites a person THEN the API SHALL answer with a link once and store only its hash.
- [x] WHEN the person answers THEN the studio SHALL exist at once, with their name, colors, subject and audience.
- [x] WHEN a link is old, used, replaced, taken back or invented THEN the answer SHALL be the same.
- [x] WHEN any two colors are chosen THEN every slide text SHALL be readable.
- [x] WHEN the answers change THEN new carousels SHALL use them and older ones SHALL stay.
- [x] WHEN a listed company or the personal studio is used THEN nothing SHALL change.
- [x] Tried with a real model for a company with another subject.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/companies_from_the_studio_ae0801.feature`

## Implementation Plan

- One module, `studio_companies`, and one function from the answers to the profile (ADR-0041).

## Decision Log

- 2026-12-29: the answers are stored and not the profile, so every company gets what is added later.

## Progress Log

- 2026-12-29: built with tests, then the whole way from the invitation to the pause was tried in a browser.
- 2026-12-29: joined with the main branch. A fault was found: the `studio/v1` pack had no phase instructions, so every
  carousel of a company made in the studio would have stopped at the outline. No test ran the pipeline for such a
  company. The files are there now, each pack a profile may name is checked for them, and a carousel of each mode is
  written from the outline to the caption in a test. Such a company also offers curiosities, like the others.
- 2026-12-29: one carousel with the real models, on a local copy, for an invented family photographer. The first texts
  were held: three slides scored 52, 62 and 68 for the voice, some said "eu noto" and "eu ajusto" though nobody told
  that, and the sources were named after the subject. Now a low slide is said again as in the personal studio (the
  same three slides got 84, 72 and 80), advice speaks to the reader, and the outline reads who published each source.
  A new plan from the same sources named the three publishers and asked the reader to save the guide. The carousel went
  to the final review and its eight slides can be read. The drawings are office objects, which say little about
  photography: the slide designs of AE-0792 are the answer to that. An older fault was seen on the way: AE-0804.

## Files Touched

- `backend/src/rag_backend/modules/studio_companies/`
- `backend/src/rag_backend/modules/business_profile/`
- `backend/src/rag_backend/agents/prompts/studio/v1/`
- `backend/src/rag_backend/agents/skills/carousel-pipeline/packs/studio/v1/`
- `docs/decisions/0041-companies-made-in-the-studio.md`

## Test Evidence

See `.agent/reports/AE-0801.dev-summary.md`.
