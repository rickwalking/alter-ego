# AE-0650 — Add strict prompt packs selected by profile

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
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

- [ ] WHEN the `legacy` pack renders any golden input THE text SHALL be byte-identical to the baseline.
- [ ] WHEN a required variable is missing in a strict pack THE SYSTEM SHALL raise a typed error and make zero model calls.
- [ ] WHEN a manifest entry points to a missing file THE application SHALL fail at startup.
- [ ] WHEN profile or source text contains Jinja syntax THE SYSTEM SHALL render it literally.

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

## Files Touched

Pending.

## Test Evidence

Pending.

## QA Report

Pending.

## Decision Log

Pending.

## Blockers

None.

## Final Summary

Pending.
