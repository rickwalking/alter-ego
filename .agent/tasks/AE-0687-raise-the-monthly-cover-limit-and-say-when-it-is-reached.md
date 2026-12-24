# AE-0687 — Raise the monthly cover limit and say when it is reached

Status: Dev Complete
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: feat/ae-0687-cover-limit
Created: 2026-12-23
Updated: 2026-12-23

## Goal

Automatic covers do not stop in the middle of a month without the owner knowing.

## Problem

Generated covers are capped at 40 per calendar month (UTC). The cap was reached on 2026-11-23 and on 2026-12-16. From then on every automatic cover was refused with `cover_generation_monthly_cap`, slide 1 kept the default photo, and only a log line said so.

## Scope

- The monthly cap goes from 40 to 100 (owner decision, 2026-12-23). The attempt ceiling stays 3x the cap.
- One Telegram message to the owner the first time in a month that an automatic cover is refused by a monthly limit. It says the limit, and when it renews.
- Every text, comment and document that states 40 or 120.

## Non-Goals

- Reusing saved covers (AE-0688).
- The cap per carousel.

## Acceptance Criteria

- [x] WHEN 40 covers were generated in a month THE 41st SHALL be accepted, and WHEN 100 were THE next SHALL be refused.
- [x] WHEN an automatic cover is refused by a monthly limit for the first time in a month THE owner SHALL get one Telegram message, and no second one that month, also after a restart.
- [x] WHEN the message cannot be sent THE run SHALL go on unaffected and the message SHALL be tried again at the next refusal.
- [x] WHEN an automatic cover is skipped for another reason THE owner SHALL get no message.

## Repro Steps

1. Record 40 succeeded generations for the owner in the current month.
2. Start an autopilot run of a point-of-view topic.
3. Slide 1 keeps the default photo and nothing is sent.

## Affected Areas

- [x] Backend
- [x] Frontend (tests or texts that state the cap)
- [x] Tests

## Dependencies

- Related: AE-0508, AE-0688

## Progress Log

### 2026-12-23

Ticket created from production logs and the generation table.

Implemented: cap 100 (attempts 300), one Telegram message per owner and UTC month. No schema change.

## Files Touched

- `backend/src/rag_backend/domain/constants/cover_generation.py` (the caps)
- `backend/src/rag_backend/modules/editorial/infrastructure/carousel_cover_autostart.py` (names the monthly limit)
- `backend/src/rag_backend/modules/autopilot/` (`domain/cover_limit.py`, `application/cover_limit_notice.py`,
  `infrastructure/cover_limit_claims.py`, `infrastructure/cover_limit_messenger.py`, wiring)
- `backend/tests/features/autopilot_cover_limit_ae0687.feature` and its tests
- `frontend/src/i18n/locales/en.json`, `pt.json` and the cover panel tests
- `docs/architecture/grokbot-image-bridge.md`, `docs/decisions/0027-grok-cover-from-library-photos.md`

## Test Evidence

See `.agent/reports/AE-0687.dev-summary.md`.

## QA Report

Pending.

## Blockers

None.
