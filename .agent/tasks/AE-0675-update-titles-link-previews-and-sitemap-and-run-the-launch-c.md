# AE-0675 — Update titles, link previews and sitemap and run the launch checks

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Frontend
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: TBD
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.5, S1.6
Created: 2026-12-22
Updated: 2026-12-22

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

- [ ] WHEN a commercial page is shared THE preview SHALL show its own title, description and image.
- [ ] WHEN a page opens with `lang` or `service` THE canonical URL SHALL leave them out.
- [ ] WHEN the sitemap is read THE new pages SHALL be listed, on the personal deployment only.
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

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.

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
