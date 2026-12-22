# AE-0648 — Store a frozen business profile snapshot on each carousel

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
Plan Item: GEN-02
Created: 2026-12-22
Updated: 2026-12-22

## Goal

Each carousel keeps the profile it was created with, through resume, retry and repair.

## Problem

If the pipeline read the live profile, an edit would change the meaning of a carousel already in progress.

## Scope

- Columns `business_profile_key` and `business_profile_snapshot` (JSON) on `carousel_projects`, both nullable, in a mixin like `carousel_content_mode.py`.
- Alembic migration **and** a deploy one-shot in the same PR, following `reel_cover_columns`. Prod does not run Alembic.
- The server stamps the deployment's profile on create. The key is returned on read, never accepted from the client, and never changes.
- A content mode the profile does not allow is refused with 422.
- Autopilot-created projects are stamped the same way.

## Non-Goals

- Backfilling old rows: NULL means `pedro`.
- Revision tables.

## Acceptance Criteria

- [ ] WHEN a carousel is created THE SYSTEM SHALL store the deployment's profile key and the full validated snapshot with its content hash.
- [ ] WHEN the profile file changes after creation THE existing carousel SHALL keep generating from its snapshot after resume and after retry.
- [ ] WHEN a request tries to set or change the key THE API SHALL refuse it.
- [ ] WHEN a carousel's profile is not the deployment's profile THE SYSTEM SHALL refuse to generate, export or publish it.
- [ ] WHEN a carousel is created on the personal deployment THE request SHALL be the same as today and THE response SHALL only add the new nullable fields.
- [ ] WHEN the one-shot runs twice THE second run SHALL be a no-op, and the schema drift gate SHALL pass on a fresh and an upgraded database.

## Gherkin Scenarios

```gherkin
Feature: Frozen business profile
  Scenario: Resume uses the original profile
    Given a paused carousel created with a seguros-de-vida snapshot
    And the profile file has since changed
    When the carousel resumes
    Then generation uses the stored snapshot

  Scenario: Old carousels keep working
    Given a carousel created before this change
    When it is resumed
    Then it resolves to pedro and its row is not rewritten

  Scenario: Mode not offered by the profile
    Given the seguros-de-vida profile
    When a pov carousel is requested
    Then the request fails with 422 and nothing is created
```

## Affected Areas

- Backend, Database, API, Deployment, Tests

## Dependencies

- Blocks: AE-0649, AE-0650, AE-0651, AE-0657, AE-0658
- Blocked by: AE-0647
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Migration, mixin, one-shot and deploy step.
2. Create and read contract.
3. Resume and retry tests.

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
