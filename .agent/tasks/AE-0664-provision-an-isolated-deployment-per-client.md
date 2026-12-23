# AE-0664 — Provision an isolated deployment per client

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Deployment
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0664-isolated-deployment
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
- [x] WHEN a personal channel variable is present THE insurance deployment SHALL fail at startup and name the variable, not its value.
- [x] WHEN the insurance deployment runs THE Scout, autopilot, chat, public blog and publication routes SHALL answer 404 or a typed refusal, and their background jobs SHALL not start; a test covers each one.
- [x] WHEN the personal deployment runs THE same routes and jobs SHALL work as today.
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

The code half is done: the startup check, the closed API and jobs, the search index name in the compose file, and the runbook. The server half waits for the owner's choice of host, cost and domain. No server was created, so isolation between two running deployments, backup, restore and rollback are not rehearsed.

## Files Touched

- `bootstrap/deployment_isolation.py`, used by `startup_validation.py` `app_factory.py` and the generation worker; `workflow_workers.py`
- `docker-compose.prod.yml`: passes `PINECONE_INDEX_NAME`
- Studio: the analytics page and the blog link of a carousel ask for nothing a company does not have
- `docs/deployment/COMPANY_DEPLOYMENT.md`

## Test Evidence

- `backend/tests/features/isolated_deployment_ae0664.feature`
- `backend/tests/unit/bootstrap/test_deployment_isolation.py`
- `backend/tests/unit/scripts_ci/test_compose_business_profile_key.py`
- `backend/tests/unit/scripts_ci/test_company_runbook_ae0664.py`
- `frontend/src/app/dashboard/analytics/page.test.tsx`
- Full backend suite passed on this branch before the last AE-0658 fixes were merged in; frontend lint, typecheck and 844 related tests pass. Mutation: CI only.

## QA Report

First review: FAIL on the company side, personal deployment unchanged. The runbook would not have produced a working server. Fixed:

- its settings left the image-bridge address to the compose default, the personal site, so startup refused them; a test now runs the runbook's settings through the compose file;
- it never created the queue's tables; the order was tried on an empty Postgres database (the step fails before the application's tables exist and passes after);
- it told the reader to install nginx on the host, which holds the ports of the container's;
- the generation worker of a company still ran the autopilot sweep, and the API kept the backlog "generate" button;
- tracing started before the check, so a refused deployment could already have reached the personal Langfuse project.

Second review: those are fixed, no regression on the personal deployment. It found that a new server could not store images: the volume of a folder the image does not have belongs to root. The image now creates the folder for its own user; the personal server's volume already belongs to that user and is not empty, so it does not change.

## Decision Log

- The API of a company deployment is a list of paths, like the pages in the studio. A route nobody listed does not exist there, and a test asks for a decision on every new one.
- The compose file never passed the search index name, so two servers with one Pinecone key would have shared one index. It now does, and startup refuses the default name.
- Startup cannot tell that a key is shared with the personal server. The runbook asks for new ones.
- The model alerts bot (`TELEGRAM_ALERTS_*`) stays allowed: it only sends, and a company may have its own.

## Blockers

The owner chooses the host, its monthly cost and the domain.

## Final Summary

Pending.
