# AE-0657 — Make the studio follow the deployment's profile

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0657-studio-profile
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-09
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The studio shows one business: the one its deployment serves.

## Problem

The wizard always offers Radar IA and Ponto de Vista, preselects the persona "Pedro", and frames all work in the personal neon dashboard.

## Scope

- The create flow follows `docs/design/business-profiles/studio-novo-carrossel.html`: formats, persona, sources, blocks, visual and publication state come from the deployment's profile.
- The profile name is shown in the header. There is no profile switch: each business has its own deployment.
- Neutral dashboard theme, through tokens, for profiles other than `pedro`. `pedro` keeps Neon.
- Login, page titles, sidebar footer and public pages of a non-personal deployment show no personal identity. Public marketing pages are turned off there.
- PT and EN strings, loading, empty and error states, keyboard use, 390 px width.

- The studio preselects the persona named "Pedro" and sends `persona_id: null` otherwise, which the server stores as "none". It must preselect the persona the profile names, so `GET /business-profile` has to return that name (from the AE-0656 review).

## Non-Goals

- Editing a profile (see AE-0662).
- Choosing or switching profiles in the interface.
- Restyling the personal deployment.

## Acceptance Criteria

- [ ] WHEN the deployment serves `seguros-de-vida` THE create form SHALL offer only that profile's formats and defaults.
- [ ] WHEN the deployment serves `pedro` THE studio and public site SHALL look and behave as today.
- [ ] WHEN the deployment serves `seguros-de-vida` THE login, dashboard, metadata and public routes SHALL show no personal name, photo, domain or neon token.
- [ ] WHEN publication is off THE publish step SHALL say so and offer export.
- [ ] WHEN the profile cannot be loaded THE screen SHALL explain it, offer a retry and keep creation disabled.
- [ ] WHEN axe runs on both deployments THE result SHALL have no serious violation.

## Gherkin Scenarios

```gherkin
Feature: Studio per deployment
  Scenario: Insurance deployment
    Given a deployment that serves seguros-de-vida
    When an operator opens the create screen
    Then only the insurance formats, sources and visual are shown

  Scenario: Personal deployment looks the same
    Given a deployment that serves pedro
    When the create screen opens
    Then the current modes, persona and neon theme are shown

  Scenario: Profile cannot be loaded
    Given the profile request fails
    When the create screen opens
    Then an error with a retry is shown and creation is disabled
```

## Affected Areas

- Frontend, Tests

## Dependencies

- Blocks: AE-0659, AE-0664
- Blocked by: AE-0648, AE-0653
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Profile query and form state.
2. Theme tokens and identity-free shell.
3. Playwright against both configurations.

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

Frontend: `lib/deployment.ts`, `lib/company-routes.ts`, `middleware.ts`, `i18n/company-messages.ts`, `modules/business-profile/`, `app/dashboard/create/company/`, `globals.css`, and the studio files whose colors now come from variables. Backend: the `GET /business-profile` response. `docker-compose.prod.yml` passes `BUSINESS_PROFILE_KEY` to the frontend.

## Test Evidence

- Gherkin: `frontend/tests/features/studio-per-deployment-ae0657.feature`.
- Full frontend suite after the review fixes: 3,664 of 3,666 passed; `check-comments.test.ts` and `duplication-gate.test.ts` failed on another test's temporary files and passed when run again. Full `npm run lint`, typecheck and production build pass.
- Backend: 24 of 24 static gates, mypy strict and the profile API tests pass. Mutation: CI only.
- Browser, production builds, mocked API, 1280 and 390 px: 40 screenshots of the personal deployment against the parent commit. 36 differ by at most 3 of 255 levels (rounding). Two are the animated home page. Two are the personas page, where one label is slightly brighter.
- axe: no serious or critical violation on any company screen.

## QA Report

Independent review of the first version: WARN, no blocker, personal studio unchanged, create form correct. What followed:

- Fixed: the final review no longer offers the blog editor on a company deployment, where it paid for a draft nobody could open.
- Fixed: the publishing calendar is off there, as chat and blog are.
- Fixed: encoded addresses (`/%61bout-pedro.jpg`, also through the image resizer) got around the block. The deployment now has a list of what it serves; anything else is not found or leads to the create screen, and a test fails when a new page is on neither list. Checked on a production build.
- Fixed: a viewer went in circles between the refusal page and its home link. They now land on the dashboard.
- Fixed: the create form explains a profile without a format it can create, and a profile's audience may not be longer than the API accepts (500 characters).
- Fixed: a finished company carousel says it is ready to download, not to publish.
- Added tests: page theme, `robots.txt` read per request, the addresses the middleware sees.
- Accepted: the personal copyright line and photo address are inside the JavaScript of a company deployment. They are never shown, and the photo itself is not found.

Second review, of these fixes: PASS, no blocker, personal studio unchanged. Two low findings:

- Fixed after it: a finished company carousel still showed "Publicado", "Publicar" and "Abrir Publicação". It now speaks of files.
- Moved to AE-0661: a company that may publish would still be offered a blog and a public site it does not have. No profile is in that position today.

## Decision Log

- The login page of a company deployment says "Estúdio" and not the company's name: the profile endpoint refuses anonymous visitors, and that stays.
- The studio sends no persona. The server already stores the company's own persona when the field is absent.
- Chat, blog and the public site are off in the frontend of a company deployment. The backend routes are not (AE-0658, AE-0664).
- **Not met on the personal deployment:** axe still reports low contrast that was there before (calendar days outside the month, the 403 button, publish buttons, the knowledge filter, some badges). Fixing it changes how the personal studio looks, which another criterion forbids.
- The browser checks were run by hand; there is no Playwright test in the repository for them.

## Blockers

None.

## Final Summary

Pending.
