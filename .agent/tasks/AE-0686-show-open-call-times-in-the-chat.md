# AE-0686 — Show open call times in the chat

Status: In Development
Tier: T2
Priority: Medium
Type: Feature
Area: Cross-cutting
Owner: Claude Code
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0686-chat-open-times
Kanban Card: TBD
Parent: AE-0670
Created: 2026-12-23
Updated: 2026-12-24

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

- [ ] WHEN a visitor asks for a call THE chat SHALL show open times returned by Cal.com, in the visitor's time zone and language. (Code done and tested; what the live model answers is open.)
- [x] WHEN the visitor picks a time THE Cal.com form SHALL open with that time and the service filled in.
- [ ] WHEN Cal.com is slow, fails or has no open time THE chat SHALL link to `/book` and name no time. (Code done and tested; what the live model answers is open.)
- [x] WHEN no scheduler link is configured THE chat SHALL link to `/book` and make no request to Cal.com.
- [ ] THE chat SHALL never say that a call is booked and never ask for personal data. (Code done and tested; what the live model answers is open.)
- [x] THE request to Cal.com SHALL carry no visitor data and SHALL be cached for a short time.
- [x] WHEN a company deployment runs THE chat SHALL not offer the owner's times.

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
    Then the chat says that it can't book, that only Cal.com confirms a booking, and shows the times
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

### 2026-12-24

Scenarios first, then the Cal.com lookup, the chat tool with prompt v6, the times in the chat window, and ten chat questions
about calls. The questions have not run on the live model yet.

The owner approved the texts of the call times and the new privacy text. Privacy page changed, main merged (AE-0693).

## Files Touched

- `backend/src/rag_backend/modules/call_times/`: the lookup and the chat tool
- `backend/src/rag_backend/agents/`: `alter_ego_agent.py`, `chat_knowledge.py`, `chat_streaming.py`, `prompts/alter_ego/v6/`
- `backend/src/rag_backend/api/`, `domain/`, `infrastructure/`: the event `call_times` and the setting `scheduler_url`
- `backend/scripts/eval/`: the new questions and checks
- `frontend/src/lib/call-times.ts`, `frontend/src/app/dashboard/chat/chat-call-times.tsx`, `frontend/src/modules/conversation/hooks/reply-extras.ts`, `frontend/src/i18n/locales/`
- `docker-compose.prod.yml`, the env templates, the deployment guide and the SSE event inventory
- The privacy page: `privacy.updated` and `privacy.booking.scheduler` in both languages, its test and feature
- Tests, features, `frontend/tests/e2e/chat-call-times.spec.ts`

## Test Evidence

See `.agent/reports/AE-0686.dev-summary.md`.

## QA Report

See `.agent/reports/AE-0686.qa.md`.

## Decision Log

- 2026-12-24: the model only learns that times are shown. The times go to the browser as their own stream event.
- 2026-12-24: only the live chat of a visitor without an account shows times. Everyone else gets the link to `/book`.
- 2026-12-24: only links of the form `https://cal.com/<user>/<event>` are looked up. A team or organization link still works on `/book`.
- 2026-12-24: the privacy page says the site only links to the scheduler. That is no longer exact. The owner approved a new wording and the new date the same day.

## Blockers

- The live run of the chat questions needs a valid key (command in the dev summary).
- The owner's decision on finding 1 of the QA report: rules in the prompt, or a filter on the streamed text.

## Final Summary

Pending.
