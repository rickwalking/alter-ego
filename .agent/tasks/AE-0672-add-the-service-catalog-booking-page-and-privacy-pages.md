# AE-0672 — Add the service catalog, booking page and privacy pages

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0672-services-booking-privacy
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.2, S1.4
Created: 2026-12-22
Updated: 2026-12-22

## Goal

A visitor picks a service and reaches the scheduler. Prices come from one place.

## Problem

There is no service data and no booking page. The privacy policy is in Portuguese only and does not mention booking.

## Scope

- One typed service catalog with stable ids: `assessment`, `sprint`, `fractional`, `partner`. It holds the amount for each language, unit, price type and booking path. Text lives in `en.json` and `pt.json`.
- English shows prices in US dollars. Portuguese shows its own prices in reais.
- Offers: assessment, $1,500 / R$ 2.500 fixed. Sprint, from $5,000 / R$ 8.000: one use case, one integration, a prototype deployed to an agreed test environment, a basic evaluation and handover. Fractional, from $3,000 / R$ 5.000 a month, up to 20 hours.
- `/book`: pick or change the service, explain the free 30-minute call, then a plain link to Cal.com with the service filled in. LinkedIn is the second way in.
- The scheduler link is configuration. The scheduler question gets an identifier set by hand.
- `/privacy` in English; `/privacidade` stays. Both say what the scheduler collects and who runs it.
- `?lang=en` and `?lang=pt` choose the interface language on `/`, `/partners` and `/book`, and are remembered. The language switcher drops `lang` when used.
- The new pages are not linked from the menu yet.

## Non-Goals

- An embedded scheduler: the security policy blocks it and stays as it is.
- Storing booking data.
- Changing `?lang=` on `/blog/[id]` and `/carousels/[id]`, where it picks the language of the content.

## Acceptance Criteria

- [x] WHEN an offer is shown THE page SHALL give the catalog's amount, unit and fixed or starting price, in US dollars in English and in reais in Portuguese.
- [x] WHEN `/book?service=` names a service THE page SHALL select it and let the visitor change it, with or without JavaScript.
- [x] WHEN `service` is missing or unknown THE page SHALL select "Unsure".
- [x] WHEN a visitor continues to the scheduler THE link SHALL carry the service and no personal data.
- [x] WHEN the scheduler link is not configured THE page SHALL offer LinkedIn and show no broken link.
- [x] WHEN `/` or `/book` opens with a valid `?lang=` THE page SHALL use that language over the cookie and the browser; an invalid value SHALL be ignored.
- [x] WHEN the switcher is used on a page opened with `?lang=` THE language SHALL change.
- [x] WHEN a privacy page opens THE text SHALL describe the booking data and name the scheduler.
- [x] WHEN a company deployment runs THE new pages SHALL not be served.

## Gherkin Scenarios

```gherkin
Feature: Booking page
  Scenario: Service carried to the scheduler
    Given a visitor on the booking page with the sprint selected
    When they continue
    Then the scheduler link carries the sprint and no personal data

  Scenario: Unknown service
    Given a booking link with a service that does not exist
    When it opens
    Then "Unsure" is selected

  Scenario: Scheduler link not configured
    Given no scheduler link is configured
    When the booking page opens
    Then LinkedIn is offered and no broken link is shown

  Scenario: Switching language after a shared link
    Given a booking page opened with lang=en
    When the visitor switches to Portuguese
    Then the page is shown in Portuguese
```

## Affected Areas

- Frontend, Tests, Docs

## Dependencies

- Blocks: AE-0673, AE-0674
- Blocked by: AE-0657

## Implementation Plan

1. Scenarios and catalog tests.
2. Catalog, `/book` and language links.
3. Privacy texts, for the owner to approve.

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [x] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.

### 2026-12-23

Started on `feat/ae-0672-services-booking-privacy`, based on the head of PR #397 (AE-0657). Scenarios and failing tests
first, then the catalog, `/book`, the privacy pages and the language links. Full frontend gates green.
PR #405 opened. External QA: WARN, fixed, then PASS.
Portuguese shows its own prices in reais. The amounts wait for the owner.

## Files Touched

- `frontend/src/constants/service-catalog.ts`, `frontend/src/lib/service-price.ts`, `frontend/src/lib/booking.ts`
- `frontend/src/app/(public)/(marketing)/book/`, `privacy/`, `privacidade/`, `privacy-policy.tsx`, `marketing-footer.tsx`
- `frontend/src/i18n/language-link.ts`, `frontend/src/middleware.ts`, `frontend/src/components/language-switcher.tsx`
- `frontend/src/i18n/locales/en.json`, `pt.json`
- `docker-compose.prod.yml`, `.github/workflows/deploy.yml`, `.env.example`, `docs/deployment/DEPLOYMENT_GUIDE.md`
- `frontend/tests/features/booking-page-ae0672.feature`, `language-links-ae0672.feature`, `public-privacy-page.feature`
- `frontend/tests/e2e/booking.spec.ts`, `helpers/app-servers.ts`, `frontend/playwright.resilience.config.ts`

## Test Evidence

See `.agent/reports/AE-0672.dev-summary.md`.

## QA Report

- `.agent/reports/AE-0672.qa.md` (mode: external, PASS after one fix round).

## Decision Log

- The scheduler link is the runtime setting `SCHEDULER_URL`, a repository variable. Unset or not https means LinkedIn.
- Each price has an amount per language in the catalog. Nothing is converted.
- Services are plain links, so choosing one needs no JavaScript and no client state.
- The footer links the privacy policy in the language of the page. It used to link the Portuguese one in English too.
- The switcher drops `lang` only where it chooses the interface language; on a post or carousel it stays.
- The privacy texts no longer name one AI provider or promise automatic deletion of chats, because the code shows neither.

## Blockers

None.

## Final Summary

Catalog, `/book`, both privacy pages and language links. The texts and the amounts in reais wait for the owner.
