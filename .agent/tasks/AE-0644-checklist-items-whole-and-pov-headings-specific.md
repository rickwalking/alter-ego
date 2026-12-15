# AE-0644 — Checklist items stay whole and POV headings stop repeating

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Pedro
Branch: fix/carousel-checklist-split-and-pov-headings
Created: 2026-12-14
Updated: 2026-12-14

## Goal

Every save-checklist item shows a whole action in both locales. POV slide headings say something specific
instead of repeating the same canned label across carousels.

## Problem

**Cut checklist items (PT and EN).** Prod carousel 8a380e59, slide 8 ("Checklist para defesa por distração"),
rendered "Registre tempo gasto em" and "Use a lentidão" in PT and "Log time spent on" in EN. The model wrote the
checklist in `body` as bold-lead paragraphs and left `summary_points` empty. The structure fill (owner autofix and
content gate repair) then built the items from the outline key points with `_split_on_words`, which puts the first
half of the words in the title and the rest in the body ("Registre tempo gasto em" | "Atividade inesperada como
alerta"). The `save_checklist` layout renders only item titles, so the second half disappears. The title-split
validator (`structured_item_split`) knew only 8 connectors, so "em", "para" and "on" passed. The fill also used a
hard-coded 36-character title budget where the `pov_hook_v1` contract allows 60.

**Repetitive headings.** Of the last 40 prod carousels, 21 have a slide headed "Por que eu digo isso", plus "Minha
leitura" and "O fato em uma frase". The POV prompts wrote those labels into the role instructions (outline v1:
`pov: "Por que eu digo isso": ...`; content v4: `"Por que eu digo isso": comece...`), and the model copied them as
headings. The prompts' example openings ("Eu vejo que...", "Eu leio isso como...") showed up the same way: "Eu vejo
o" opens 7 bodies and "Eu não trato" 4.

## Scope

- `checklist_leads.bold_lead_pairs`: bold-lead body paragraphs become (lead, first following sentence) pairs, and
  the summary fill tries them before the outline key points. A lead over the title budget is skipped, never cut.
- The fill reads the summary-point budgets from the contract (`summary_budget_of`).
- `_TITLE_CONNECTORS` gains Portuguese and English prepositions and articles, counted only when lowercase (so
  "Plano A" is not a cut). The fill's cut and word split never leave one at the end of a title.
- Prompts: content `v5` and outline `v2` for `carousel_pov` and `carousel_pov_news`. They require specific
  headings and forbid label headings, ask for deeper pov/point/twist bodies (mechanism + consequence, close to
  the limit), vary body openings, require standalone checklist titles in `summary_points`, and write save key
  points as "Action: why". `POV_PROMPT_OUTLINE_VERSION` is new; the caption stays on `v1`.

## Non-Goals

- No change to the checklist layout (it still renders titles only).
- No contract budget change (`pov_hook_v1` limits unchanged).
- No backfill of already generated carousels.

## Acceptance Criteria

- [x] A save slide whose body holds 3+ bold-lead paragraphs gets its checklist items from them.
- [x] Fewer than 3 leads falls back to the outline key points, then to the content slides.
- [x] The fill uses the contract's summary budgets (60/90 on `pov_hook_v1`).
- [x] No filled title ends on a preposition or article; the validator reports "Registre tempo gasto em",
  "Log time spent on" and "Use a lentidão para", and leaves "Plano A" alone.
- [x] The POV content (v5) and outline (v2) prompts forbid label headings and drop the canned labels; v4/v1 kept.

## Repro Steps

1. Generate a POV carousel where the save slide comes back with the checklist in `body` and no `summary_points`.
2. Let the content gate repair (or owner autofix) fill the structure.
3. Slide 8 renders titles cut mid-phrase in PT and EN.

## Affected Areas

- [x] Backend
- [ ] Frontend
- [x] Tests

## Dependencies

None.

## Progress Log

### 2026-12-14

Root-caused from prod data (carousel 8a380e59 slide 8 extras + heading frequency over the last 40 carousels).
Fix, prompts v5/v2, Gherkin and unit tests written.

## Files Touched

- `backend/src/rag_backend/application/services/carousel/checklist_leads.py` (new)
- `backend/src/rag_backend/application/services/carousel/structure_fill.py`
- `backend/src/rag_backend/application/services/carousel/owner_autofix_fill.py`
- `backend/src/rag_backend/application/services/carousel/copy_hygiene_text.py`
- `backend/src/rag_backend/application/services/carousel/content_gate_repair.py`
- `backend/src/rag_backend/application/services/carousel/owner_autofix_plan.py`
- `backend/src/rag_backend/domain/constants/pov_prompts.py`, `backend/src/rag_backend/agents/pov_outline_mixin.py`
- `backend/src/rag_backend/agents/prompts/carousel_pov{,_news}/v5/`, `.../v2/outline.yaml`, READMEs
- `backend/tests/features/carousel_checklist_items_and_pov_headings_ae0644.feature`
- `backend/tests/unit/application/test_checklist_items_ae0644.py`, two version-pin updates

## Test Evidence

Pending.

## QA Report

Pending.

## Blockers

None.
