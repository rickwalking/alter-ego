# AE-0675 — Update titles, link previews and sitemap and run the launch checks

Status: Dev Complete
Tier: T2
Priority: Medium
Type: Feature
Area: Frontend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0675-link-previews
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.5, S1.6
Created: 2026-12-22
Updated: 2026-12-24

## Goal

Shared links describe the consultancy, search engines find the new pages, and the launch is checked in production.

## Problem

The site title and description present the chatbot and say it "knows everything". The sitemap does not know the new pages. No uptime check was found.

## Scope

- Titles, descriptions and preview image for the homepage, `/partners`, `/book` and `/privacy`.
- Canonical URLs without `lang` or `service`.
- New pages in the sitemap.
- An external uptime check on the homepage and `/book`.
- The launch checks below, recorded in the dev summary.

## Non-Goals

- hreflang links: both languages share one URL.
- Analytics.

## Acceptance Criteria

- [x] WHEN a commercial page is shared THE preview SHALL show its own title, description and image.
- [x] WHEN a page opens with `lang` or `service` THE canonical URL SHALL leave them out.
- [x] WHEN the sitemap is read THE new pages SHALL be listed, on the personal deployment only.
- [ ] WHEN the site is down THE owner SHALL be alerted.
- [ ] WHEN a test call is booked, moved and cancelled THE scheduler SHALL show the right time zone and service each time.
- [ ] WHEN the previous public URLs are opened in production THE pages SHALL work.

## Gherkin Scenarios

```gherkin
Feature: Launch checks
  Scenario: Shared partner link
    Given a link to the partner page
    When it is shared
    Then the preview describes the partnership, not the chatbot

  Scenario: Canonical URL
    Given the booking page opened with a service and a language
    When its canonical URL is read
    Then it has neither

  Scenario: Company deployment
    Given a deployment that serves a company profile
    When its sitemap is requested
    Then the commercial pages are not listed
```

## Affected Areas

- Frontend, Tests, Deployment, Docs

## Dependencies

- Blocks: none
- Blocked by: AE-0657, AE-0674

## Implementation Plan

1. Metadata and sitemap.
2. Uptime check.
3. Launch checks in production.

## QA Checklist

- [x] Security reviewed
- [x] Code quality reviewed
- [ ] Acceptance criteria validated
- [x] Edge cases tested
- [x] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.

### 2026-12-24

Titles, link previews, canonical URLs and the sitemap are built. Both blockers, AE-0657 and AE-0674, are on main. The uptime check and the launch checks are left for a person, after the deploy.

## Files Touched

- `frontend/src/lib/page-metadata.ts`, `site-url.ts`, `frontend/src/constants/site-metadata.ts`
- `frontend/src/app/`: `layout.tsx`, `sitemap.ts`, the homepage, `/partners`, `/book`, `/privacy` and `/privacidade`
- `frontend/public/link-preview-en.png`, `link-preview-pt.png`
- `frontend/public/redesign.html` (deleted), `frontend/public/carousel-deepseek/index.html`, `carousel-spacex/index.html`
- `frontend/src/i18n/locales/en.json`, `pt.json`
- `frontend/tests/features/`, `frontend/tests/e2e/link-previews.spec.ts`, the two Playwright configs

## Test Evidence

See `.agent/reports/AE-0675.dev-summary.md`, which also has the launch checklist and the uptime comparison.

## QA Report

See `.agent/reports/AE-0675.qa.md`.

## Decision Log

- Titles and descriptions reuse approved site texts. The pages share one image per language, with the homepage's headline.
- No `og:url`: a network that follows it would read the page without `lang` and show a Portuguese link in English.
- The old mock-up `/redesign.html` is deleted by the owner's decision, so this previous URL answers 404. The "Back" link of two old carousel pages leads to `/carousels` instead.
- The company deployment already answers not found for its sitemap, in the middleware, so the sitemap itself has no check.

## Blockers

None.

## Final Summary

Shared links describe the consultancy and search engines find the new pages. The last three criteria wait for the launch.
