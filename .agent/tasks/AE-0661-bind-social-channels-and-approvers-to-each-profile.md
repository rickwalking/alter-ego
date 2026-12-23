# AE-0661 — Bind social channels and approvers to each profile

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: After the beta
Plan Item: GEN-08
Created: 2026-12-22
Updated: 2026-12-22

## Goal

Each profile publishes only to its own accounts, approved by its own people.

## Problem

`TELEGRAM_OWNER_CHAT_ID` and `META_IG_USER_ID` are environment values with no link to a profile, an approver list or a check before sending.

## Scope

- Channel binding with provider, account id, credential reference and authorized actors.
- Check at approval and again right before sending.
- Let a profile with claim rules publish. Startup refuses it today (AE-0658). Before it is allowed, publishing must check again, on the saved copy: the claims in the caption, LinkedIn posts, slides, title and blog post in both languages, and that the stored persona and rubric still match the approved starter kit.

- The publish page of a company that may publish offers only the channels it has. Today it would also offer the blog and the public site, which a company deployment does not have (`publish-artifact-tools.tsx` checks only the profile's permission), and the company wording speaks of downloading, not publishing.

## Non-Goals

- Storing tokens in a profile.

## Acceptance Criteria

- [ ] WHEN the account or actor does not match the profile THE SYSTEM SHALL refuse before the provider call and audit it.
- [ ] WHEN an approval is delivered twice THE SYSTEM SHALL create one publish job.
- [ ] WHEN a binding is revoked THE scheduled jobs SHALL be blocked.
- [ ] WHEN the saved copy breaks a claim rule, or the persona or rubric differs from the approved kit, THE SYSTEM SHALL refuse to publish.
- [ ] WHEN the provider result is unknown THE SYSTEM SHALL reconcile before any retry.

## Gherkin Scenarios

```gherkin
Feature: Channel binding
  Scenario: Wrong account
    Given a carousel bound to one account
    When a job targets another account
    Then it is refused before the provider call

  Scenario: Approval delivered twice
    Given an authorized reviewer
    When the same approval arrives twice
    Then one publish job exists
```

## Affected Areas

- Backend, Database, API, Tests

## Dependencies

- Blocks: AE-0665
- Blocked by: AE-0659
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Plan and skeptical review after the beta.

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
