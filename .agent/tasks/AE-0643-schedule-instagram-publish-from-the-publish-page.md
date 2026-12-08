# AE-0643 — Schedule an Instagram publish from the publish page

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Pedro
Agent Lane: architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Created: 2026-12-08
Updated: 2026-12-08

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

- [ ] The owner schedules an approved, or final-review-waiting, carousel from the publish page; it publishes at the
      chosen time through the existing publish job.
- [ ] A carousel scheduled from the dashboard shows as scheduled on its Telegram card, and the reverse.
- [ ] Cancel returns the carousel to unscheduled; "Publicar agora" while scheduled publishes at once and clears the
      schedule.
- [ ] Past and more-than-30-days times are refused with a clear message.
- [ ] A carousel created on the dashboard (no autopilot run) can be scheduled.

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

1. Architect: run vs. separate schedule record for carousels without an autopilot run.
2. Backend endpoints reusing the AE-0370 transitions and due tick.
3. Publish page picker reusing the AE-0404 slot logic.

## Progress Log

### 2026-12-08

Ticket created from the owner's request; split from the AE-0642 hotfix.

## Blockers

None.
