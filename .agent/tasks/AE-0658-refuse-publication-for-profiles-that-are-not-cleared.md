# AE-0658 — Refuse publication for profiles that are not cleared

Status: In Development
Tier: T2
Priority: Critical
Type: Feature
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0658-publication-guard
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

- A profile with claim rules cannot be switched on at all yet: checking the saved copy, the persona and the rubric again right before publishing moved to AE-0661.

## Non-Goals

- Real channel bindings (see AE-0661).

## Acceptance Criteria

- [x] WHEN any publish path runs for `seguros-de-vida` THE SYSTEM SHALL refuse before the provider call; a test covers every path in the inventory.
- [x] WHEN a publish path is added without the check THE architecture test SHALL fail, proven by a seeded violation.
- [x] WHEN a snapshot is missing its publication field or cannot be read THE SYSTEM SHALL refuse.
- [x] WHEN the deployment's profile no longer allows publication THE SYSTEM SHALL refuse a carousel whose snapshot still allows it, including a job scheduled earlier, before the provider call.
- [x] WHEN the snapshot does not allow publication THE SYSTEM SHALL refuse even if the deployment's profile now does.
- [x] WHEN a `pedro` carousel is published THE behavior SHALL be the same as today.
- [x] WHEN public pages list carousels THE decks of a profile that is not cleared SHALL not appear.
- [x] WHEN a profile with claim rules enables publication THE application SHALL fail at startup, and name the missing registration or approval.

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

- `modules/business_profile/`: the check, the SQL condition, the audit row, the startup rule
- `infrastructure/external/graph_write_guard.py`, `meta_instagram_publisher.py`, `modules/autopilot/infrastructure/graph_json.py`, `meta_graph.py`: the last check before Meta
- `modules/publishing/infrastructure/`, `modules/autopilot/`, `application/services/scheduled_publish_service.py`, `api/routes/`: each path
- `docs/plans/business-profile-inventory.md`: the list of publish paths

## Test Evidence

- `tests/unit/modules/business_profile/test_publication_clearance.py`
- `tests/integration/carousel_consolidation/test_profile_publication_guard_ae0658.py`
- `tests/unit/scripts_ci/test_publish_paths_are_guarded_ae0658.py`, with a seeded violation of each kind
- Full backend suite, unit and integration: everything passed except two avatar tests, which met the new refusal first. They now clear publication and pass.
- 24 of 24 static gates. Integrity scan: no blocker. Mutation: CI only.
- The public condition was also run on Postgres: only decks without a profile and cleared decks are returned.

## QA Report

Independent review: WARN. No way for an uncleared carousel to reach Instagram or the ads, and no regression for the personal profile. What followed:

- Fixed: blog images looked only at the deployment's profile, not at the carousel's own.
- Fixed: a public blog post was still readable when the stored profile of its carousel was damaged.
- Fixed: one damaged row could fail the whole public list on Postgres.
- Fixed: withdrawing publication also blocked pausing a running ad.
- Added tests for the checks that could be removed unnoticed: Story, boost, repost, blog images and posts without a carousel.
- Fixed: the architecture test trusted a helper by its name, and missed three ways of marking a row public.
- Accepted: the gallery and the blog list still show the title of a carousel whose stored profile is damaged but says it may publish. Opening it is refused.
- Accepted: one Telegram approval stores two audit rows, and a refusal inside a Meta client is on the job and in the log, without an audit row.
- Accepted: the site has no text of its own for this refusal. A company does not see the publish buttons.

These fixes have not been reviewed again.

## Decision Log

- A refusal inside a Meta client is raised as that client's own permanent error, so the jobs end the attempt as for any other failure and do not retry.
- Telegram is refused before the final review is approved, because every approval there publishes or schedules next.
- Rendering a finished deck again is not a publish path and stays allowed.
- The check of claims, persona and rubric right before publishing moved to AE-0661. Nothing in the beta may publish for a profile with claim rules, and startup enforces it.

## Blockers

None.

## Final Summary

Pending.

### Note from AE-0655

The claims of the saved copy are not checked again after the final approval. Startup refuses publication for a profile with claim rules until that exists; the work is in AE-0661.
