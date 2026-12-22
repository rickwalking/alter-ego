# AE-0649 — Take creator identity and CTA copy from the profile

Status: In Development
Tier: T2
Priority: High
Type: Bug
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0649-profile-identity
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

- [x] WHEN a `pedro` deck is rendered THE HTML SHALL equal the baseline golden.
- [x] WHEN a `seguros-de-vida` deck is rendered THE denylist scanner SHALL find zero matches in HTML, caption, alt text and file metadata, in PT and EN.
- [x] WHEN the profile has no website THE CTA SHALL contain no link element or empty gap.
- [x] WHEN the required avatar is missing THE final review SHALL be blocked with a typed reason.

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

Implemented. The slides read one `SlideIdentity` built from the project's own creator fields and the profile stored on the carousel; the module-level defaults are gone. The export copies only that profile's avatar. Approving the final review of a carousel whose profile needs an avatar the release does not ship fails with 409 `carousel_avatar_missing`.

QA round 1 failed: "publicar agora" and scheduling, from the site or Telegram, approve the review themselves, and the avatar refusal raised inside that background run was lost, so the carousel was published. The refusal now comes before the run starts. The site answers 409 `carousel_avatar_missing`, Telegram names the avatar, and the review stays open with nothing changed.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/identity.py` and the CTA, POV and page templates that use it
- `backend/src/rag_backend/application/services/carousel/carousel_export_assets.py`, `final_review_avatar.py`, `editorial_workflow_service.py`
- `backend/src/rag_backend/domain/constants/carousel_cta.py` (defaults removed)
- `backend/src/rag_backend/modules/autopilot/` (persona fallback), `backend/src/rag_backend/modules/business_profile/` (facade, avatar error)
- `backend/src/rag_backend/modules/editorial/infrastructure/carousel_automation_run.py`, `backend/src/rag_backend/api/routes/carousels/publishing.py`, `publish_schedule.py` (the avatar check before an approve that publishes)
- `backend/tests/integration/test_publish_missing_avatar.py`
- `backend/tests/features/profile_slide_identity.feature` and its tests

## Test Evidence

- Full backend suite in nine shards with their own databases: 9,767 passed, 2 skipped.
- Personal baseline: 20 tests pass and no golden changed.
- The denylist scan finds nothing in the insurance decks (both offered modes, three slide contracts, PT and EN, with captions and alt texts) or in the exported artwork's file metadata, and does find the personal deck.
- Mutation runs in CI only.

## QA Report

Pending.

## Decision Log

- The project's own creator name, handle and avatar win over the profile; the website and the CTA sentence always come from the profile. This matches what the personal deck already printed.
- The dashboard's default persona (`frontend/src/constants/create.ts`) moves with the other studio defaults in AE-0657, and the blog's default persona in AE-0663, as the inventory lists them.
- The insurance mark file is not in the repository yet, so an insurance carousel cannot pass final review until AE-0653 adds it. That is the intended block.

- The caption line under a slide now names a project's own handle when it has one and no creator name. Before, it printed the owner's handle there. The personal baseline has no such project, so a test covers it.
- The avatar check accepts any avatar set on the project without opening the file: a legacy URL may be remote, and checking only some of them would newly block personal carousels.
- A final approve that fails for another reason inside its background run is still reported as applied to the publish that follows. That was so before this ticket and is not changed here; it needs its own ticket.
- The insurance mark needs its own `COPY` line in `backend/Dockerfile` (AE-0653).

## Blockers

None.

## Final Summary

Pending.
