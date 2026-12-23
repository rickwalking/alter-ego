# AE-0677 — Keep what the model wrote on a company slide

Status: In Development
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Agent Lane: developer → qa → release
Branch: fix/ae-0677-company-copy-quality
Kanban Card: TBD
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A company's carousel shows whole sentences and states each rule with its condition.

## Problem

The first two insurance carousels written by the real models passed every check and were not good enough to show:

- Points cut in the middle of a sentence: "Atualize o estado" / "Civil se houver separação". The model had written three good points. The draft parser dropped them and the slide was filled by cutting the outline's sentences in two.
- A rule without its condition: "sem beneficiário indicado" where art. 115, § 3º says "indicados ou legais".
- A promise nobody refused: "comprovar subsistência garante o valor".
- A slide text that repeats its title, and a caption that lists the titles and ends with "Siga o perfil.".
- 22 minutes for the text. The first 3.5 are spent summing up law texts that every later step reads whole.

## Scope

- The points a model writes are kept when the carousel uses a company's prompt pack.
- `business/v2`: the slide writer reads the cited article; the outline keeps conditions whole; the caption is written from the slide texts and ends with the profile's own sentence. `business/v1` stays as released.
- "Garante o valor" and "guarantees the amount" are refused by the life insurance rules.
- Sources shipped with a profile are not summed up by a model.

## Non-Goals

- The personal carousels. They lose the model's points in the same way; changing that is the owner's decision.
- The time spent on the opening sentence and on rewriting slides.

## Acceptance Criteria

- [x] WHEN the model writes three complete points THE company's slide SHALL show them.
- [x] WHEN a rule slide cites an article THE writer's prompt SHALL contain that article.
- [x] WHEN a slide promises the amount THE claim rules SHALL refuse it in both languages.
- [x] WHEN the research runs THE shipped sources SHALL reach no model.
- [x] WHEN a personal carousel is written THE prompts and the draft SHALL be the same as before.
- [ ] WHEN the same topics are written again by the real models THE defects above SHALL be gone.

## Gherkin Scenarios

`backend/tests/features/company_copy_quality_ae0677.feature`

## Affected Areas

- Backend, Prompts/LLM, Tests

## Dependencies

- Blocks: AE-0659
- Blocked by: AE-0664

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Personal profile goldens pass
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Found by reading the first carousels written by the real models. Fixed on this branch, stacked on AE-0664.

### 2026-12-23

Six carousels written by the real models so far, read against the law text. The automatic checks flagged none of the errors below.

| Topic | Version | Time | Result |
|---|---|---|---|
| Who receives | before | 22 min | cut sentences, a lost condition, "garante o valor" |
| Waiting period | before | 22 min | cut sentences, text repeats the title |
| Who receives | fixed | 14 min | whole sentences, conditions kept; some filler |
| Payment deadline | fixed | 12 min | 120-day limit tied to the wrong rule; an opening the source cannot answer |
| Payment deadline | tightened prompts | 13 min | both gone; does not mention that the regulator may extend the 30 days to 120 |
| Waiting period | tightened prompts | 11 min | whole sentences, conditions kept; wrong tone for a text about suicide, no support contact, and "covers any" blocked it by mistake |

The body slides are fixed in all three topics. The captions were not: all three were still made of the slide titles, because the caption prompt received nothing else. It now receives the slide texts and explains one rule. To be confirmed with a new carousel.

The waiting-period topic is not suitable for the presentation.

An expert still has to read every carousel against its source before it is published.

## Files Touched

- `agents/written_points.py`, `agents/content_draft_agent.py`
- `agents/prompts/business/v2/`, `agents/prompts/packs/business/v2.yaml`, the skill instructions of `business/v2`
- `application/services/carousel/research_synthesis.py`, `claims_gate.py`, `slide_policy_context.py`
- `domain/claim_patterns.py`
- `application/services/carousel/editorial_distribution_generation.py`, `carousel_template/prompts.py`, `agents/prompts/pack_variables.py`

## Test Evidence

- `backend/tests/unit/agents/test_company_copy_quality_ae0677.py`

## QA Report

Independent review on 2026-12-22: no blockers. Its two main findings are fixed and tested: an icon the slides cannot draw no longer blocks a carousel, and a test covers the step that hands the cited article to the writer. Open: the last acceptance criterion (the caption). The caption change came after this review.

## Decision Log

- A point needs a title and a text. With fewer than three complete ones the slide takes its points from the outline, as before.
- The digests of the released packs (`legacy`, `business/v1`) did not change.

## Blockers

None.

## Final Summary

Pending.
