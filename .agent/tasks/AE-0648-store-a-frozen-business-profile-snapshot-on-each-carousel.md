# AE-0648 — Store a frozen business profile snapshot on each carousel

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0648-profile-snapshot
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

- [x] WHEN a carousel is created THE SYSTEM SHALL store the deployment's profile key and the full validated snapshot with its content hash.
- [x] WHEN the profile file changes after creation THE carousel SHALL still read its stored snapshot after resume and after retry. (Generation starts to use those values in AE-0649.)
- [x] WHEN a request tries to set or change the key THE API SHALL refuse it.
- [x] WHEN a carousel's profile is not the deployment's profile THE SYSTEM SHALL refuse to generate, export or publish it, except cover and blog generation and the autopilot copy fixer.
- [x] WHEN a carousel is created on the personal deployment THE request SHALL be the same as today and THE response SHALL only add the new nullable fields.
- [x] WHEN the one-shot runs twice THE second run SHALL be a no-op, and the schema drift gate SHALL pass on a fresh and an upgraded database.

## Gherkin Scenarios

```gherkin
Feature: Frozen business profile
  Scenario: Resume uses the original profile
    Given a paused carousel created with a seguros-de-vida snapshot
    And the profile file has since changed
    When the carousel resumes
    Then the carousel reads the stored snapshot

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

Implemented. A new carousel stores the deployment's profile key and the frozen profile with a SHA-256 hash of its content; both are written on create only. All three places that create a carousel (API, chat tool, autopilot) call the same stamp, and a test fails when a new one forgets it.

The profile is checked before a workflow starts, resumes or is re-driven, before the chat tools edit copy, images or design, before slides are rendered, before finalize and republish, before an artifact version is built, and before a release, an Instagram publish or a Story. Another deployment's carousel gets 409 `carousel_profile_not_served_here`; a mode the profile does not offer gets 422 `content_mode_not_offered_by_profile`.

Independent QA failed the first version. Fixed: the frontend schema lacked `business_profile_key`; rendering, finalize, republish and the chat tools ran without the profile check; a refused carousel stopped the republish sweep and the publish ticks for the ones behind it; an unreadable stored profile raised a raw validation error; `POST /{id}/publish` could save blog text before refusing; the one-shot had no second attempt; the stamping test only counted files.

## Files Touched

- `backend/src/rag_backend/modules/business_profile/` (snapshot, stamp and read rules)
- `backend/src/rag_backend/infrastructure/database/models/carousel_business_profile.py`, `backend/alembic/versions/f6a7b8c9d0e2_carousel_business_profile.py`
- `backend/src/rag_backend/infrastructure/database/business_profile_columns.py`, `backend/src/rag_backend/scripts/business_profile_columns.py`, `.github/workflows/deploy.yml`
- `backend/src/rag_backend/modules/editorial/infrastructure/deployed_profile_guard.py` and its callers
- `backend/src/rag_backend/api/` (request guard, response field, error handler), `docs/architecture/openapi.json`
- `backend/tests/features/business_profile_snapshot.feature` and its tests

## Test Evidence

- Full backend suite on Python 3.13, split into nine shards with their own databases. Two tests that pin the latest migration and the publish response were then updated and pass.
- `backend:migrations` and `backend:schema-drift`: PASS on Postgres 16. The one-shot test runs it twice on a table without the columns.
- Static gates (format, lint, lint-diff, strict-diff, type, imports, arch-ratchet, docstrings, dead-code, inline-prompts, gherkin-refs, comments, openapi-fresh, bandit, integrity, duplication): PASS.
- Personal baseline: 20 tests pass, no golden changed. Publish response golden: one added line, `business_profile_key`.
- The unit folders the mutation job uses also pass from a copy laid out like that job's. Mutation itself runs in CI only.
- `backend:pip-audit`: FAIL on advisories in orjson 3.11.8 and pillow 13.0.0, which this ticket does not touch. No fixed release exists yet.

## QA Report

Pending.

## Decision Log

- No generation step reads profile values yet. The stored profile is validated before each run; AE-0649 and later tickets make the prompts and slides use it, through `carousel_profile`.
- A stored profile that is missing, changed or unreadable raises `UnusableSnapshotError` (409 `carousel_profile_snapshot_unusable`). `tests/fixtures/business_profile_snapshots/` holds the profiles as this release stores them, and a test reads them with the current model, so a model change that would strand existing carousels fails CI. A new field needs a default; removing one needs a conversion in `thaw`.
- The background publish sources treat a refused carousel as missing and log its code: its run ends instead of being retried first on every tick.
- `scripts/seed_production.py` inserts old personal carousels with raw SQL and stays unstamped; NULL already means `pedro`.
- Cover image generation and blog generation from an existing carousel and the autopilot copy fixer are not checked separately. Each deployment has its own database, so the check is a second line of defense.

## Blockers

None.

## Final Summary

Pending.
