# AE-0650 — Add strict prompt packs selected by profile

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0650-prompt-packs
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-03
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The profile decides which prompts run, and a missing variable stops before any LLM call.

## Problem

Versions are picked by constants spread over several files. Jinja's default `Undefined` renders a missing value as an empty string, so a prompt can silently lose its topic.

## Scope

- A pack manifest that maps capability, content mode and locale to a prompt domain, name and version.
- A `legacy` pack that points at today's versions and keeps today's renderer.
- `StrictUndefined` and a typed variables model for new packs only.
- Profile text, sources and feedback are passed as delimited data, never as template source.
- Pack name, version and hash in the Langfuse metadata.

## Non-Goals

- Editing any existing prompt file.
- Turning on StrictUndefined for legacy prompts.

## Acceptance Criteria

- [x] WHEN the `legacy` pack renders any golden input THE text SHALL be byte-identical to the baseline.
- [x] WHEN a required variable is missing in a strict pack THE SYSTEM SHALL raise a typed error and make zero model calls.
- [x] WHEN a manifest entry points to a missing file THE application SHALL fail at startup.
- [x] WHEN profile or source text contains Jinja syntax THE SYSTEM SHALL render it literally.

## Gherkin Scenarios

```gherkin
Feature: Prompt packs
  Scenario: Legacy prompts are untouched
    Given a pedro carousel
    When its outline prompt is rendered
    Then the text equals the baseline golden

  Scenario: Missing topic
    Given a carousel on a strict pack with no topic
    When its hook prompt is requested
    Then a typed error is raised and no model is called

  Scenario: Template syntax in a source
    Given a source that contains "{{ secret }}"
    When it is rendered into a strict prompt
    Then it appears as plain text
```

## Affected Areas

- Backend, Prompts/LLM, Observability, Tests

## Dependencies

- Blocks: AE-0652
- Blocked by: AE-0648
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Manifest and resolver.
2. Route existing callers through `legacy`.
3. Strict environment for new packs.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Personal profile goldens pass
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the generalization plan, narrowed for the presentation beta.

Implemented. `agents/prompts/packs/legacy.yaml` lists the prompt files in use today; the outline, hook, slide, caption and translation callers ask for a capability and the carousel's profile picks the file. Packs other than `legacy` check their values before rendering, refuse unknown names and delimit outside text. Startup checks every shipped pack.

## Files Touched

- `backend/src/rag_backend/agents/prompts/` (`packs/legacy.yaml`, `pack_outside_text.py`, `pack_manifest.py`, `pack_render.py`, `pack_variables.py`, `pack_errors.py`, `registry.py`)
- `backend/src/rag_backend/domain/constants/prompt_packs.py`, `domain/models/prompt_scope.py`
- the outline, hook, slide, caption and translation callers; the version constants they used are gone
- `backend/src/rag_backend/bootstrap/startup_validation.py`, `infrastructure/monitoring_langfuse.py`
- `backend/tests/features/prompt_packs.feature` and its tests; `docs/plans/business-profile-inventory.md`

## Test Evidence

- Full backend suite in nine shards: every shard passes. Three baseline tests named version constants this ticket removed; `sources.json` was regenerated after checking that no rendered text changed, and QA compared 24 personal carousels before and after with no difference.
- Backend gates run one by one: all pass except `pip-audit`, which reports the advisories accepted in AE-0667. `check-integrity.sh backend` has no blockers. Mutation runs in CI only.
- QA round 1 found that chat carousels of another profile still used the personal prompts. The caller tests in `tests/unit/agents/test_prompt_pack_callers.py` cover that path now.

## QA Report

Pending.

## Decision Log

- No prompt file was edited. The legacy pack keeps today's renderer, where a missing value is empty.
- The chat tool keeps the fixed contract for the personal profile. Any other pack has no prompts for that contract, so its chat carousels take the default mode and contract of their profile, and a fixed contract on such a pack raises instead of using the personal prompts.
- A strict template that prints a value without the `data` filter stops startup, unless the value is listed as written by the application.
- LinkedIn posts imitate the owner's writing samples and do not go through a pack, so other packs do not get them. Their prompts are outside the beta.
- A manifest has no locale key. The slides are written in Portuguese and translated, so the locale is the `translation` capability plus the `locale` value the prompts already receive.
- The autofix, slide fix, gate repair and copy budget prompts stay shared by every pack: they repair text against the contract. The skill files placed in front of the prompts move to packs in AE-0652.
- The insurance profile names `business/v1`, which AE-0652 adds. Until then an insurance generation stops with a typed error and never uses the personal prompts.
- The caption builder keeps its lazy import of the prompt registry (application to agents, already in the import baseline). The integrity marker on that line repeats the one the file's other builders carry; no new pair was added.
- The personal baseline's `sources.json` was regenerated. The removed entries are the version constants that moved into `packs/legacy.yaml`, whose checksum replaces them. No rendered prompt, HTML or CSS golden changed.

## Blockers

None.

## Final Summary

Pending.
