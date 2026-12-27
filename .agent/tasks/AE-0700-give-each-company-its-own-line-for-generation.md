# AE-0700 — Give each company its own line for generation

Status: Done
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0700-company-queues
Created: 2026-12-25
Updated: 2026-12-27

## Goal

One company's carousels never hold up another company, a person at the screen goes before automatic work, and the screen
says when a carousel is waiting.

## Problem

All generation work shares one line, in arrival order, one job at a time. In a live test on 2026-12-25 a company's outline
waited 24 minutes behind the owner's automatic carousels and then took 7. Each approval joins the end of the line again,
so one carousel waits several times. Meanwhile the screen said "Generating: Outline", with a clock that counted the wait.

## Decisions

- **The company of a job** is the business profile of its carousel. No profile is the owner's studio. No new column.
- **Turns.** The next job comes from the company that has waited longest since its last job started.
- **Inside one company:** owner recovery and final-review refresh first, as today; then steps a person approved; then
  automatic carousels; then arrival order.
- **Where.** The dispatcher, which already runs every 10 seconds, works out the order and writes it as the priority of the
  waiting PgQueuer jobs. A new job starts at the end until the next pass. If a pass fails, the order stays as it was and
  work goes on.
- A running job is never stopped to let another pass.
- One job at a time stays. Two at once is AE-0701.

## Non-Goals

- More than one job at a time (AE-0701).
- Paid priority, or a different weight per company.
- Controls for a company to reorder its own line.

## Acceptance Criteria

- [x] WHEN two companies have work waiting THE next job SHALL come from the one whose last job started longest ago.
- [x] WHILE a company has five carousels waiting WHEN another company adds one THE new one SHALL run after the job that is
      running now, not after the five.
- [x] WHEN a person approves a step THE step SHALL run before automatic carousels of the same company.
- [x] WHEN only the owner's studio has work THE order SHALL be the same as before this change, except that a step a person
      approved goes before automatic carousels.
- [x] WHEN a job waits for a retry THE new order SHALL NOT start it earlier than its retry time.
- [x] WHILE a carousel waits THE screen SHALL say that it is waiting and how many are ahead, and SHALL NOT count the wait as
      generation time.
- [x] THE count SHALL NOT reveal another company's name, topic or number of carousels in progress by company.
- [x] THE owner's Queue page SHALL show the owner's carousels in the order that the worker follows, and SHALL keep hiding
      other companies' carousels.
- [x] IF working out the order fails THEN generation SHALL go on in the last known order and the failure SHALL be logged.

## Gherkin Scenarios

- `backend/tests/features/company_generation_lines_ae0700.feature`

## Implementation Plan

1. Pure function: waiting jobs, last start per company, running job -> order. Unit and property tests: nobody starves,
   the owner's order alone is unchanged.
2. Store query: waiting runs with their company and kind; last start per company.
3. Dispatcher step that writes the order; Postgres test with the real PgQueuer dequeue.
4. Queue positions and the Telegram text use the same function.
5. Workflow state returns `waiting` and `ahead`; the progress banner has a waiting state in both languages.
6. Amend ADR-0026.

## Affected Areas

- Backend: generation queue, autopilot queue board, workflow state
- Frontend: carousel progress banner, Queue page

## Dependencies

- Blocks: AE-0701

## Risks

- PgQueuer's priority also carries owner recovery and final-review refresh. Their rules must survive the new values.
- With one job at a time, a long automatic carousel (31 to 40 minutes) still holds everybody until it ends.

## Progress Log

### 2026-12-25

Ticket created from the live test.

Implemented with tests on the real queue. See `.agent/reports/AE-0700.dev-summary.md`.

## Final Summary

Merged in #432 on 2026-12-25 (UTC) and live on production.
