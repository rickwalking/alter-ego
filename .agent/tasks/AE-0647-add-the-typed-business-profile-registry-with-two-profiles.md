# AE-0647 — Add the typed business profile registry with two profiles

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

Code asks a resolver for a business profile. `pedro` and `seguros-de-vida` both load and validate.

## Problem

There is no single place that says who a carousel belongs to.

## Scope

- Domain model `BusinessProfile` and its parts, strict Pydantic (`extra="forbid"`), in a new `modules/business_profile` built from `modules/_template`.
- `BusinessProfileRepository` protocol with a YAML implementation, and a resolver where a missing key means `pedro`.
- Move the two drafts in `docs/design/business-profiles/profiles/` into the module.
- References (persona, prompt pack, template, gates, modes) are checked at startup for `active` and `beta` profiles.
- `seguros-de-vida` ships as `draft`, because the parts it references arrive in later tickets. A draft may have missing references. A deployment configured with a draft starts only when a non-production setting allows drafts. AE-0659 moves it to `beta`.
- Setting `BUSINESS_PROFILE_KEY` picks the one profile a deployment serves. Unset means `pedro`, so production needs no change.
- `GET /api/business-profile`, authenticated: key, display name, status, modes and publication flag of that profile.

## Non-Goals

- Editing profiles, database storage (see AE-0662).
- Using the profile in the pipeline (next tickets).

## Acceptance Criteria

- [ ] WHEN a profile has an unknown field, a bad color or URL, or a missing required field THE loader SHALL fail with a typed error naming the field.
- [ ] WHEN a value looks like a credential THE loader SHALL reject the file.
- [ ] WHEN an `active` or `beta` profile references a prompt pack, template, mode or gate that does not exist THE application SHALL fail at startup.
- [ ] WHEN a production deployment is configured with a `draft` profile THE application SHALL fail at startup.
- [ ] WHEN the setting is unset THE deployment SHALL serve `pedro`; WHEN the key is unknown THE application SHALL fail at startup, never default.
- [ ] WHEN a client sends a profile key THE API SHALL not use it to choose a profile.
- [ ] WHEN `pedro` is loaded THE values SHALL equal the current constants, proven by a test.

## Gherkin Scenarios

```gherkin
Feature: Business profile registry
  Scenario: The deployment serves one profile
    Given a deployment configured with seguros-de-vida
    When a signed-in user asks for the business profile
    Then only seguros-de-vida is returned, without internal prompt text

  Scenario: A missing key means the personal profile
    Given a carousel row with no business profile key
    When its profile is resolved
    Then the pedro profile is returned

  Scenario: An invalid profile stops startup
    Given a beta profile that references a template that does not exist
    When the application starts
    Then startup fails and names the file and the field
```

## Affected Areas

- Backend, API, Tests

## Dependencies

- Blocks: AE-0648, AE-0656
- Blocked by: AE-0646
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Model and loader, tests first.
2. Resolver and startup check.
3. List endpoint.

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
