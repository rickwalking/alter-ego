# AE-0809 — The research facts reach every checker whole

Status: Dev Complete
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0809-facts-not-cut
Created: 2026-12-30
Updated: 2026-12-30

## Goal

Whoever checks a text against the research reads all of the research.

## Problem

`sanitize_llm_input` cuts every text at 10,000 characters. That limit is meant for what people type, but the research
facts went through it too. The facts of an insurance carousel have about 42,000 characters, so three checkers read less
than a quarter of them. The research judge then wrote that "the excerpts do not say" a deadline the law states, and the
check of the fresh texts took the true deadline out of the slides.

## Scope

- Facts and source texts have their own limit, `MAX_FACTS_CHARS`, 120,000 characters.
- A checker that still gets a part is told so, and the cut is logged.
- New versions of the three prompts that read the facts.

## Who cuts what

Measured on the 189 carousels of the local test databases (185 have facts, the longest 42,869 characters).

| Caller | Text | Longest seen | Lost before |
|---|---|---|---|
| `research_judge.settle` | all facts | 42,869 | yes, in 101 carousels |
| `text_revision.only_what_was_told` (`told_drafts`, `told_revision`) | all facts | 42,869 | yes, the same 101 |
| `text_revision.revise_texts` (a change a person asks for) | all facts | 42,869 | yes, the same 101 |
| `outline_agent`, `pov_outline_mixin`, `outline_revision` | each source by itself | 10,000 | only the end of a full web page, by the length of the line that names its site |
| `source_synthesis_agent` | each source by itself | 10,000 | no, but a longer source of a studio would be |
| `research_judge.fit`, `read_wish` | 700 characters of each source | 700 | no, a beginning is all it judges from |
| `quality_agent` (rubric evaluation of the API) | sources sent with the request | not stored | no carousel step uses it |
| `slide_editor/model_writer`, `picture_designer`, `picture_wish_reader` | texts of the slides, wishes | under 10,000 | no, they get no facts |
| `persona_agent`, `carousel_rubric_judge`, `team_notes`, blog writer, covers, palettes | slide texts, notes, own shorter limits | under 10,000 | no |
| `api/routes/.../editorial_workflow.py`, `api/dependencies/agents.py` | a source a person pastes | 6,975 | above 10,000: typed text, not changed |
| `research_tool.scrape_url` (`RESEARCH_TEXT_MAX_CHARS`) | one web page | 40,694 | yes: 9 of 309 stored pages (3 different ones) were cut at 10,000 |

`sanitize_llm_input` also takes out `<`, `>`, `(` and `)`. 147 of the 189 carousels have parentheses in their facts, none has
an angle bracket. It mostly joins words ("Evandro em 1905 e"), but a formula changes: "(1 + taxa) elevado" becomes
"1 + taxa elevado". A "< 200 mg" in a source would lose its sign. Not changed here.

## Non-Goals

- The limit of what people type, and the characters that are taken out.
- The limit of one web page. The writer and the checker read the same beginning of it, so nothing true is taken out for
  that reason. A cut page is logged now.
- Corrections that carousels already have.

## Acceptance Criteria

- [x] WHEN the facts have up to 120,000 characters THEN every checker SHALL read them whole.
- [x] WHEN facts are cut THEN it SHALL be logged, and the checker SHALL be told that it reads a part.
- [x] WHEN a checker reads a part THEN it SHALL be told not to take a statement out, nor correct it, for being absent.
- [x] A checker SHALL be told never to write that a source does not say something.
- [x] A wrong deadline SHALL still be corrected, measured with real models (Kimi, see the dev summary).
- [x] Injection phrases SHALL still be taken out of facts, and facts SHALL still be marked as data.
- [x] Text people type SHALL keep its limit.
- [ ] The existing timeouts SHALL hold, measured with the models of production.
  The local stack answers with other models; there no check got slower than 51 seconds, of 300 to 360 allowed.

## Gherkin Scenarios

- `backend/tests/features/facts_not_cut_ae0809.feature`

## Found, not fixed

- The facts hold the summary and the points of a web page, not its text, while the plan is made from the text. So the
  check takes out true things that only the page says. On one stored story it did so in 5 of 8 runs, before and after
  this change ("the works stopped", "the dam of the dock company").
- Corrections stored by carousels made before keep their wording, also the false ones.

## Decision Log

- 2026-12-30: 120,000 characters are about 40,000 tokens. The models in use and their fallbacks have contexts of 262,000
  tokens or more, and a studio may run on one with 200,000. An answer may take 32,000.
- 2026-12-30: the released prompts stay; `research_judge/v2`, `carousel_story_check/v2` and `carousel_text_revision/v2`
  hold only the files that change.

## Progress Log

- 2026-12-30: ticket and scenarios written.
- 2026-12-30: built and measured, see `.agent/reports/AE-0809.dev-summary.md`.
