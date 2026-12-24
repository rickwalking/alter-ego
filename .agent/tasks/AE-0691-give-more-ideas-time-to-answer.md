# AE-0691 — Give "Mais ideias" time to answer

Status: Dev Complete
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0691-more-ideas-time-limit
Created: 2026-12-24
Updated: 2026-12-24

## Goal

"Mais ideias" in the cover prompt field returns three to six ideas, usually in under half a minute. The user sees that it is
working, and can try again when it fails.

## Problem

One call asks the fast model for six ideas and is cut off after 12 seconds, twice. On the live model six ideas took 22.5 seconds,
and about a minute with a longer prompt while other calls ran. Two ideas took 14 to 27 seconds. So the button very probably fails.

## Scope

- Three calls at the same time, two ideas each, on a new prompt version that gives each call its own kind of photo.
- One failed call does not lose the ideas of the others. A second round only when fewer than three ideas are usable.
- A limit per call and for the whole request.
- The form says that the AI is working, and offers a retry when it fails.
- The limits on the way: browser, Next.js proxy, nginx, rate limit, model queue.

## Non-Goals

- The scene of an automatic cover (AE-0689): two ideas, 60 seconds per call.
- The curated suggestions.

## Acceptance Criteria

- [x] WHEN the user asks for ideas THE server SHALL ask for two ideas in each of three concurrent calls, each about another kind of photo.
- [x] WHEN a call fails or is late THE server SHALL keep the ideas of the other calls.
- [x] WHEN 30 seconds have passed and three ideas are usable THE server SHALL answer without the late calls.
- [x] WHEN fewer than three ideas are usable THE server SHALL ask once more, and the request SHALL end within 75 seconds.
- [x] WHEN two calls give the same idea, or the same place and pose, THE server SHALL keep one.
- [x] WHILE the ideas load THE form SHALL say so and keep the suggestions; WHEN the request fails THE form SHALL offer a retry.
- [x] The scene of an automatic cover SHALL not change.
- [x] WHEN a model call is cancelled THE model's circuit breaker SHALL accept a new probe.

## Gherkin Scenarios

- `backend/tests/features/cover_prompt_ideas_time_ae0691.feature`
- `frontend/tests/features/cover-prompt-ideas-time-ae0691.feature`

## Affected Areas

- Backend: cover ideas service, prompt `cover_prompt/v4`, model queue
- Frontend: cover prompt field, Next.js proxy limit
- Docs: `docs/backend/llm-model-routing.md`

## Dependencies

- Blocked by: AE-0689 (same code)
- Related: AE-0509, AE-0562, AE-0609, AE-0399

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-24

Ticket created after the live timings of AE-0689. Implemented on top of that branch (PR 416), then rebased
onto main once it was merged. On the live model three runs took 29 to 31 seconds and gave 4, 4 and 6 ideas.

## Files Touched

See the pull request.

## Test Evidence

See `.agent/reports/AE-0691.dev-summary.md`.

## QA Report

See `.agent/reports/AE-0691.qa.md`.

## Decision Log

- Three calls of two ideas instead of one call of six: a call's time grows with the number of ideas, and one late call no longer loses all.
- The whole request ends within 75 seconds, because the edge proxy gives up at about 100 seconds.

## Blockers

None.
