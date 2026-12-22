# AE-0645 — Generalize the carousel pipeline for business profiles

Status: Intake
Tier: T3
Priority: High
Type: Epic
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: none
Phase: Epic
Plan Item: GEN-01..12
Created: 2026-12-22
Updated: 2026-12-22

## Goal

One codebase serves several businesses, each in its own deployment. The personal profile keeps its exact output, and a life-insurance profile is ready to present as a beta.

## Problem

Identity, tone, sources and visuals are written into code for one technology brand. An insurance project rendered today still prints `marinssolutions.com` and "eu traduzo IA em decisões reais" on a neon deck (`docs/design/business-profiles/baseline/seguros-renderer-atual.webp`).

## Scope

- Beta wave, in order:
  1. AE-0646: Freeze the personal profile baseline with golden tests
  2. AE-0647: Add the typed business profile registry with two profiles
  3. AE-0648: Store a frozen business profile snapshot on each carousel
  4. AE-0649: Take creator identity and CTA copy from the profile
  5. AE-0650: Add strict prompt packs selected by profile
  6. AE-0651: Add the educational content mode and its contract
  7. AE-0652: Write the business prompt pack for every carousel step
  8. AE-0653: Build the Etiqueta slide template with an object library
  9. AE-0655: Block unsupported life insurance claims
  10. AE-0656: Create the seguros de vida persona, rubric and sources
  11. AE-0654: Block slop in slides and copy with a deterministic gate
  12. AE-0657: Make the studio follow the deployment's profile
  13. AE-0658: Refuse publication for profiles that are not cleared
  14. AE-0664: Provision an isolated deployment per client
  15. AE-0659: Rehearse the beta presentation end to end
- After the beta, not needed for the presentation:
  - AE-0660: Drive topic discovery from the profile
  - AE-0661: Bind social channels and approvers to each profile
  - AE-0662: Edit business profiles in the dashboard
  - AE-0663: Give chat and blog a profile, or turn them off
  - AE-0665: Evaluate quality and run the assisted pilot

## Non-Goals

- Shared multi-tenancy, self-service sign-up, Gmail or Google Calendar.
- Publishing from the insurance profile during the beta.
- Restyling the personal profile.

## Acceptance Criteria

- [ ] WHEN the personal profile creates a carousel THE SYSTEM SHALL produce the same prompts, policy and HTML as the baseline goldens.
- [ ] WHEN the insurance profile creates a carousel THE SYSTEM SHALL produce a reviewed, exportable PT and EN deck with no personal identity in it.
- [ ] WHEN the insurance deployment runs THE SYSTEM SHALL share no database, index, media, queue, cache or credential with the personal one.
- [ ] WHEN a third profile is added in a test THE SYSTEM SHALL need data files only, with no code change.
- [ ] WHEN the beta wave is complete THE epic dev summary SHALL hold the per-ticket table, gate results and rehearsal evidence.

## Gherkin Scenarios

```gherkin
Feature: Business profiles
  Scenario: The personal profile is unchanged
    Given a carousel created without a business profile
    When it is generated and rendered
    Then its prompts, policy and HTML equal the baseline goldens

  Scenario: The insurance profile carries no foreign identity
    Given a carousel created with the seguros-de-vida profile
    When it is generated and rendered
    Then no prompt, slide, caption or metadata mentions Pedro, his site or AI content

  Scenario: An unknown profile stops the deployment
    Given a deployment configured with an unknown business profile key
    When it starts
    Then startup fails with a typed error
```

## Affected Areas

- Backend, Frontend, Database, API, Prompts/LLM, Tests, Docs, Deployment

## Dependencies

- Blocks: all children
- Blocked by: none
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Run the beta wave in dependency order, one branch and PR per ticket.
2. Rehearse the presentation.
3. Decide which post-beta tickets to schedule.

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
