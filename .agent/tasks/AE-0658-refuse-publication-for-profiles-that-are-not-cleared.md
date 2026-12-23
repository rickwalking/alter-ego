# AE-0658 — Refuse publication for profiles that are not cleared

Status: Intake
Tier: T2
Priority: Critical
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-08
Created: 2026-12-22
Updated: 2026-12-22

## Goal

An insurance deck cannot reach Pedro's Instagram, blog or LinkedIn by any path.

## Problem

The insurance deployment has its own data and no personal credentials (AE-0664). One copied environment file would undo that, and the code would then publish an insurance deck to Pedro's account without complaint. The check in code is the second barrier.

## Scope

- One fail-closed check, `ensure_profile_can_publish`, at the last step before each external call and at each entry point: manual, Telegram, scheduled, autopilot, story, reel, boost, blog and public carousel pages.
- Typed refusal, audit event and a clear message.
- Unknown or unreadable profile counts as not cleared.
- Both must allow it: the profile the deployment runs now, and the snapshot frozen with the carousel.
- A profile can enable publication only with a broker registration and a recorded approval from the insurance company.

- Before publishing for a profile with claim rules, check that the stored persona and rubric still match the approved starter kit (from the AE-0656 review).

## Non-Goals

- Real channel bindings (see AE-0661).

## Acceptance Criteria

- [ ] WHEN any publish path runs for `seguros-de-vida` THE SYSTEM SHALL refuse before the provider call; a test covers every path in the inventory.
- [ ] WHEN a publish path is added without the check THE architecture test SHALL fail, proven by a seeded violation.
- [ ] WHEN a snapshot is missing its publication field or cannot be read THE SYSTEM SHALL refuse.
- [ ] WHEN the deployment's profile no longer allows publication THE SYSTEM SHALL refuse a carousel whose snapshot still allows it, including a job scheduled earlier, before the provider call.
- [ ] WHEN the snapshot does not allow publication THE SYSTEM SHALL refuse even if the deployment's profile now does.
- [ ] WHEN a `pedro` carousel is published THE behavior SHALL be the same as today.
- [ ] WHEN public pages list carousels THE decks of a profile that is not cleared SHALL not appear.
- [ ] WHEN a profile enables publication without a registration or approval THE application SHALL fail at startup.

## Gherkin Scenarios

```gherkin
Feature: Publication guard
  Scenario Outline: Insurance decks cannot be published
    Given an approved seguros-de-vida carousel
    When <path> tries to publish it
    Then it is refused before any provider call and an audit event is stored
    Examples:
      | path                   |
      | the publish page       |
      | a Telegram button      |
      | a scheduled job        |
      | the autopilot          |

  Scenario: Personal publishing is unchanged
    Given an approved pedro carousel
    When it is published
    Then it follows the current flow

  Scenario: Publication turned off after the deck was scheduled
    Given a carousel frozen and scheduled while its profile allowed publication
    And the deployment's profile no longer allows it
    When the scheduled job runs
    Then it is refused before any provider call

  Scenario: Unreadable snapshot
    Given a carousel whose profile snapshot cannot be read
    When it is published
    Then it is refused
```

## Affected Areas

- Backend, API, Observability, Tests

## Dependencies

- Blocks: AE-0659, AE-0664
- Blocked by: AE-0648
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. List every publish path.
2. Guard and tests per path.
3. Skeptical review before merge.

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

### Note from AE-0655

The final approval checks the saved copy against the claim rules, but the caption, the LinkedIn posts and the slides can still be edited after it. When a profile with claim rules is allowed to publish, `ensure_profile_can_publish` must run the claim check on the saved copy again (`final_review_claims.py` shows how to read it). The blog post in both languages and the title are never checked for claims before that point, so check them there too. A slide edit returns a report without claims; show them there.
