# AE-0664 — Provision an isolated deployment per client

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Deployment
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-11
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The insurance profile runs in its own deployment, on the same release, with nothing shared with the personal one.

## Problem

There is one deployment. `deploy.yml` targets one server, rewrites one `.env`, and every credential in it belongs to Pedro.

## Scope

- A second deployment from the same images, with `BUSINESS_PROFILE_KEY=seguros-de-vida` and its own database, vector index, media storage, queue, cache, checkpoints, domain, users and secrets.
- Startup check that refuses a non-personal profile when a personal channel variable is set (`META_IG_USER_ID`, `TELEGRAM_OWNER_CHAT_ID`, `GROKBOT_API_KEY`).
- Scout, autopilot, chat, public blog and publication off in the beta, in the API and the background jobs, not only in the studio. AE-0657 already closes the pages.
- They are turned off as a group for any profile that is not the personal one, decided at startup. AE-0663 may later give chat and blog a profile and open them again; this ticket does not wait for it.
- Deployed by hand from a chosen release. A merge to `main` keeps deploying only the personal server.
- Runbook: create, update, back up, restore, roll back, remove.
- Host and monthly cost proposed to the owner before anything is created.

## Non-Goals

- Shared multi-tenancy.
- Automated self-service provisioning.
- Any change to the personal server.

## Acceptance Criteria

- [ ] WHEN a client is provisioned THE steps SHALL need configuration only, with no code change.
- [ ] WHEN a unique test document exists in one deployment THE other SHALL not return it by search, chat or API.
- [ ] WHEN a session, API key or webhook secret from one deployment is used on the other THE request SHALL be refused.
- [ ] WHEN a personal channel variable is present THE insurance deployment SHALL fail at startup and name the variable, not its value.
- [ ] WHEN the insurance deployment runs THE Scout, autopilot, chat, public blog and publication routes SHALL answer 404 or a typed refusal, and their background jobs SHALL not start; a test covers each one.
- [ ] WHEN the personal deployment runs THE same routes and jobs SHALL work as today.
- [ ] WHEN a commit lands on `main` THE insurance deployment SHALL not change.
- [ ] WHEN backup, restore and rollback are rehearsed THE carousels in progress SHALL be preserved.

## Gherkin Scenarios

```gherkin
Feature: Isolated deployments
  Scenario: No cross reads
    Given a test document in the personal deployment only
    When the insurance deployment searches for it
    Then nothing is returned

  Scenario: Foreign credential
    Given a session from the personal deployment
    When it is used on the insurance deployment
    Then the request is refused

  Scenario Outline: Personal features are off
    Given the insurance deployment
    When <feature> is requested
    Then it is refused and no background job for it is running
    Examples:
      | feature         |
      | the Scout       |
      | the autopilot   |
      | the chat        |
      | the public blog |
      | a publication   |

  Scenario: Personal credential copied by mistake
    Given an insurance deployment with Pedro's Instagram account id set
    When it starts
    Then startup fails and names the variable
```

## Affected Areas

- Deployment, Database, Tests, Docs

## Dependencies

- Blocks: AE-0659, AE-0665
- Blocked by: AE-0657, AE-0658
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Host and cost proposal, approved by the owner.
2. Architecture plan and skeptical review.
3. Configuration, startup check and isolation tests.
4. Runbook and rehearsal.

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
