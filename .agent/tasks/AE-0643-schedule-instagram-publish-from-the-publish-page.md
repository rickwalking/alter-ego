# AE-0643 — Schedule an Instagram publish from the publish page

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Pedro
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0643-dashboard-schedule
Kanban Card: TBD
Created: 2026-12-08
Updated: 2026-12-09

## Goal

From the dashboard publish page the owner picks a day and time, and the carousel goes out on Instagram at that time,
the same way the Telegram "🗓 Agendar" flow does today.

## Problem

Scheduling exists only in Telegram (AE-0370, AE-0404): the autopilot run moves to `scheduled` with `scheduled_at`, and
the worker tick publishes it when due. The publish page offers only "Publicar agora" (AE-0624), so a carousel edited and
reviewed on the dashboard must either go out immediately or be scheduled from the Telegram card. A carousel created on
the dashboard has no autopilot run, so it has no scheduling at all. Raised by the owner on 2026-12-08 while publishing
carousel a5166221.

## Scope

- Publish page, Instagram tab: a "Agendar" action next to "Publicar agora" with the AE-0404 picker (day, then time,
  recommended slot, America/Sao_Paulo), and, while scheduled, the scheduled time plus "Cancelar agendamento" and
  "Publicar agora".
- API: schedule, reschedule and cancel for a carousel; the publish status read returns `scheduled_at`.
- Carousel with an autopilot run: reuse the run's `awaiting_owner → scheduled` transition, the final-review approval
  (`FinalReviewApproval`) and the due-tick publish, so Telegram and the dashboard show the same schedule.
- Carousel without an autopilot run: architect decides between creating a run for it and a separate schedule record the
  same due tick reads.
- Same refusals as Telegram: past times, more than 30 days ahead, carousel no longer approved at the due time
  (`expired`, nothing published).

## Non-Goals

- LinkedIn scheduling.
- Learned or per-niche slot times.
- Changing the Telegram flow.

## Acceptance Criteria

- [x] The owner schedules an approved, or final-review-waiting, carousel from the publish page; it publishes at the
      chosen time through the existing publish job.
- [x] A carousel scheduled from the dashboard shows as scheduled on its Telegram card, and the reverse.
- [x] Cancel returns the carousel to unscheduled; "Publicar agora" while scheduled publishes at once and clears the
      schedule.
- [x] Past and more-than-30-days times are refused with a clear message.
- [x] A carousel created on the dashboard (no autopilot run) can be scheduled.

## Gherkin Scenarios

```gherkin
Feature: Schedule an Instagram publish from the publish page

  Scenario: Schedule an approved carousel for a recommended slot
    Given an approved carousel on the publish page
    When the owner picks tomorrow at 18:00 and confirms
    Then the publish page shows it scheduled for tomorrow 18:00
    And at 18:00 the carousel is published on Instagram

  Scenario: Cancel a schedule
    Given a carousel scheduled for tomorrow 18:00
    When the owner cancels the schedule
    Then the carousel is no longer scheduled and nothing is published at 18:00

  Scenario: Refuse a time in the past
    Given an approved carousel on the publish page
    When the owner picks a time that already passed
    Then the schedule is refused with a message and nothing is stored

  Scenario: A carousel withdrawn before its time is not published
    Given a carousel scheduled for tomorrow 18:00
    When its final review is reopened before 18:00
    Then at 18:00 the schedule expires and nothing is published
```

## Delta

### ADDED

- Schedule / cancel endpoints and publish-page schedule UI.

### MODIFIED

- Publish status read includes `scheduled_at`.

### REMOVED

- None.

## Affected Areas

- Backend: autopilot schedule application services, publishing routes.
- Frontend: publish page Instagram tab.
- Database: possibly a schedule record for carousels without a run (architect).
- API: new schedule endpoints.
- Tests: Gherkin + unit + integration.
- Docs: `docs/architecture/grokbot-autopilot.md` scheduling section.
- Prompts/LLM: none.
- Observability: schedule / due / expired log events (reuse AE-0370 names).
- Deployment: a new column or table needs a deploy one-shot in the same PR.

## Dependencies

- Blocks: none.
- Blocked by: none.
- Related: AE-0370, AE-0404, AE-0624, AE-0642.

## Implementation Plan

See `.agent/reports/AE-0643.arch-plan.md`.

1. Backend: `SiteSchedule` service, `autopilot_site_publish_schedules` table + store, run-less due sweep on the worker tick.
2. Telegram parity: site schedule/unschedule notices with the scheduled/review keyboards; status read returns `scheduled_at`.
3. API: slots read, PUT/DELETE schedule, status `scheduled_at`; OpenAPI regenerated.
4. Frontend: schedule panel on the Instagram tab (days, times, other time, scheduled state).

## Decision Log

- 2026-12-09 — Carousel without an autopilot run: a separate schedule record (new table
  `autopilot_site_publish_schedules`), not a synthetic run. A run needs a scout topic candidate, and a fake one would leak
  into caps, queue board and insights. The PR ships an idempotent Alembic migration (skips when the table exists); prod also creates
  missing tables with `create_all` at startup, so no deploy one-shot is needed (that is only for a new column on an
  existing table).
  No ADR: same rules as ADR-020 scheduling (own queue, nothing sent to Graph while waiting, a missed slot expires).
- 2026-12-09 — Scheduling approves the final review at schedule time and releases nothing, as on Telegram; the due
  sweep publishes only a carousel still `approved_for_publish`.
- 2026-12-09 — Site transitions use their own reasons (`site_scheduled`, `site_rescheduled`, `site_unscheduled`) so the
  Telegram card can say the change came from the site.

## Progress Log

### 2026-12-08

Ticket created from the owner's request; split from the AE-0642 hotfix.

### 2026-12-09

Architect plan written (`.agent/reports/AE-0643.arch-plan.md`); ticket moved to Ready.
Implemented backend (site schedule service, run-less table + due sweep, Telegram site notices, routes) and the
publish-page schedule section; gates green except mutation (CI only). See `.agent/reports/AE-0643.dev-summary.md`.
PR #381 opened; CI green including backend mutation. External QA round 1 WARN (auth-variant tests missing);
fixed in 69b5c5164; confirmation round PASS. Ticket to Review.

## Test Evidence

Run 2026-12-09 against a throwaway `postgres:16` (`DATABASE_URL` set), each gate on its own:

- Backend pass: format, lint, lint-diff, blanket-ignore, strict-diff, type, imports, arch-ratchet, docstrings,
  dead-code, inline-prompts, gherkin-refs, comments, redis-factory, autopilot-env, healthcheck-loopback, openapi-fresh,
  integrity, duplication, bandit, pip-audit, migrations, schema-drift, diff-cover (93% of 528 changed lines).
- backend:test: 9604 passed, 2 skipped. `GATES_JSON: {"pass":1,"fail":0,"skip":0,"results":[{"gate":"backend:test","status":"PASS"}]}`
- Frontend pass: gherkin-refs, lint, lint-changed, component-types, typecheck, build, duplication, dead-code,
  duplication-tests, dead-files, legacy-guard, legacy-inventory, test, security, format, integrity, schema-drift.
- New tests: 37 backend unit, 12 backend integration (routes, run path with the real repository and outbox, due
  sweep on its session), 18 frontend unit + 2 page tests.
- Mutation: CI only (AE-0448); `backend / Mutation (blocking ≥75%)` green on PR #381.
- QA fixes: 3 integration tests (401, 403, due order) and 1 relabeled test; 15/15 schedule integration tests pass.

## QA Report

- `.agent/reports/AE-0643.qa.md` (mode: external, PASS).

## Blockers

None.
