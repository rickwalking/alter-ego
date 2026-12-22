# AE-0649 — Take creator identity and CTA copy from the profile

Status: Intake
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-05
Created: 2026-12-22
Updated: 2026-12-22

## Goal

No slide, caption or export shows an identity its profile did not declare.

## Problem

The CTA prints `marinssolutions.com` and the AI tagline even when a project has its own creator. Fallbacks to Pedro's name, handle and photo sit in seven places: `carousel_cta.py`, `strategies/cta.py`, `strategies/cta_follow.py`, `slides.py`, `pov_shell.py`, `content_mode_brief.py`, `html_template.py`, plus the avatar in `carousel_export_assets.py`.

## Scope

- Name, handle, website, avatar and CTA sentences come from the snapshot. A project's own `creator_*` fields still win for name, handle and avatar.
- A null website renders no element.
- A missing avatar blocks final review where the contract requires one.
- The persona fallback by the name "Pedro" (`autopilot/pov_constants.py`, `project_inputs.py`, `frontend/src/constants/create.ts`) becomes the profile's persona.

## Non-Goals

- Changing the CTA design of the personal profile.
- Chat identity (see AE-0663).

## Acceptance Criteria

- [ ] WHEN a `pedro` deck is rendered THE HTML SHALL equal the baseline golden.
- [ ] WHEN a `seguros-de-vida` deck is rendered THE denylist scanner SHALL find zero matches in HTML, caption, alt text and file metadata, in PT and EN.
- [ ] WHEN the profile has no website THE CTA SHALL contain no link element or empty gap.
- [ ] WHEN the required avatar is missing THE final review SHALL be blocked with a typed reason.

## Gherkin Scenarios

```gherkin
Feature: Profile identity on slides
  Scenario: Insurance CTA
    Given a seguros-de-vida carousel
    When the CTA slide is rendered
    Then it shows the profile's name, handle and sentence
    And it does not show marinssolutions.com or the AI tagline

  Scenario: Personal CTA is unchanged
    Given a pedro carousel
    When the CTA slide is rendered
    Then the HTML equals the baseline golden

  Scenario: Missing avatar
    Given a profile without an approved avatar
    When final review is requested
    Then it is blocked and the reason names the avatar
```

## Affected Areas

- Backend, Frontend, Tests

## Dependencies

- Blocks: AE-0653
- Blocked by: AE-0648
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Pass an identity object to the strategies.
2. Remove module-level defaults.
3. Run the scanner in PT and EN.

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
