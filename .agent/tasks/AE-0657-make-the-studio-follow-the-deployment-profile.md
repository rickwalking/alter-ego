# AE-0657 — Make the studio follow the deployment's profile

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-09
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The studio shows one business: the one its deployment serves.

## Problem

The wizard always offers Radar IA and Ponto de Vista, preselects the persona "Pedro", and frames all work in the personal neon dashboard.

## Scope

- The create flow follows `docs/design/business-profiles/studio-novo-carrossel.html`: formats, persona, sources, blocks, visual and publication state come from the deployment's profile.
- The profile name is shown in the header. There is no profile switch: each business has its own deployment.
- Neutral dashboard theme, through tokens, for profiles other than `pedro`. `pedro` keeps Neon.
- Login, page titles, sidebar footer and public pages of a non-personal deployment show no personal identity. Public marketing pages are turned off there.
- PT and EN strings, loading, empty and error states, keyboard use, 390 px width.

- The studio preselects the persona named "Pedro" and sends `persona_id: null` otherwise, which the server stores as "none". It must preselect the persona the profile names, so `GET /business-profile` has to return that name (from the AE-0656 review).

## Non-Goals

- Editing a profile (see AE-0662).
- Choosing or switching profiles in the interface.
- Restyling the personal deployment.

## Acceptance Criteria

- [ ] WHEN the deployment serves `seguros-de-vida` THE create form SHALL offer only that profile's formats and defaults.
- [ ] WHEN the deployment serves `pedro` THE studio and public site SHALL look and behave as today.
- [ ] WHEN the deployment serves `seguros-de-vida` THE login, dashboard, metadata and public routes SHALL show no personal name, photo, domain or neon token.
- [ ] WHEN publication is off THE publish step SHALL say so and offer export.
- [ ] WHEN the profile cannot be loaded THE screen SHALL explain it, offer a retry and keep creation disabled.
- [ ] WHEN axe runs on both deployments THE result SHALL have no serious violation.

## Gherkin Scenarios

```gherkin
Feature: Studio per deployment
  Scenario: Insurance deployment
    Given a deployment that serves seguros-de-vida
    When an operator opens the create screen
    Then only the insurance formats, sources and visual are shown

  Scenario: Personal deployment looks the same
    Given a deployment that serves pedro
    When the create screen opens
    Then the current modes, persona and neon theme are shown

  Scenario: Profile cannot be loaded
    Given the profile request fails
    When the create screen opens
    Then an error with a retry is shown and creation is disabled
```

## Affected Areas

- Frontend, Tests

## Dependencies

- Blocks: AE-0659, AE-0664
- Blocked by: AE-0648, AE-0653
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Profile query and form state.
2. Theme tokens and identity-free shell.
3. Playwright against both configurations.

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
