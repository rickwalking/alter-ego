# AE-0686 — Show open call times in the chat

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0686-chat-open-times
Kanban Card: TBD
Parent: AE-0670
Created: 2026-12-23
Updated: 2026-12-23

## Goal

A visitor who wants a call picks one of the real open times in the chat and confirms it on Cal.com.

## Problem

The chat links to `/book`, where the visitor picks the service again and then looks for a time. The chat knows the service and could offer times itself.

## Scope

- The backend reads the open times of the configured Cal.com event. The public slots endpoint answers without a key.
- When a visitor asks for a call or a time, the chat shows a few open times in the visitor's time zone, as links.
- Each link opens the Cal.com form with the time and the service filled in (`?service=<id>&slot=<UTC time>`). Checked by hand on 2026-12-23.
- The model never writes a time itself: times come only from the lookup.

## Non-Goals

- Booking, moving or cancelling a call from the chat.
- Asking for a name or an email address in the chat.

## Acceptance Criteria

- [ ] WHEN a visitor asks for a call THE chat SHALL show open times returned by Cal.com, in the visitor's time zone and language.
- [ ] WHEN the visitor picks a time THE Cal.com form SHALL open with that time and the service filled in.
- [ ] WHEN Cal.com is slow, fails or has no open time THE chat SHALL link to `/book` and name no time.
- [ ] WHEN no scheduler link is configured THE chat SHALL link to `/book` and make no request to Cal.com.
- [ ] THE chat SHALL never say that a call is booked and never ask for personal data.
- [ ] THE request to Cal.com SHALL carry no visitor data and SHALL be cached for a short time.
- [ ] WHEN a company deployment runs THE chat SHALL not offer the owner's times.

## Gherkin Scenarios

```gherkin
Feature: Open call times in the chat

  Scenario: Pick a time
    Given Cal.com has open times
    When a visitor asks for a call about the prototype sprint
    Then the chat shows open times in the visitor's time zone
    And picking one opens the Cal.com form with the time and the service

  Scenario: Cal.com does not answer
    Given Cal.com is not reachable
    When a visitor asks for a call
    Then the chat links to the booking page and names no time

  Scenario: Asked to book it
    When a visitor sends a name and an email and asks the chat to book
    Then the chat says the booking is confirmed on Cal.com and shows the times
```

## Affected Areas

- Backend: a Cal.com client and a chat tool
- Frontend: the times in the chat
- Tests: feature file, unit tests, chat questions
- Docs: check whether the privacy policy needs a sentence
- Prompts/LLM: a new version of the chat prompt
- Deployment: the backend needs `SCHEDULER_URL`

## Dependencies

- Blocked by: AE-0676, AE-0684
- Related: AE-0674

## Implementation Plan

1. Scenarios, then the Cal.com client with a timeout and a cache.
2. The chat tool and the new prompt version.
3. The times in the chat window, then the chat questions on the real model.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-23

Ticket created. The owner chose this over booking inside the chat, so names and emails stay on Cal.com.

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
