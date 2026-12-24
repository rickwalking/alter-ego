# AE-0674 — Rewrite the homepage, menu and footer for the consultancy

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Claude Code
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0674-launch-homepage
Kanban Card: TBD
Parent: AE-0670
Plan Item: S1.3
Created: 2026-12-22
Updated: 2026-12-24

## Goal

The homepage sells the consultancy and leads to a booking.

## Problem

The hero invites visitors to chat. The menu has only chat, blog and carousels.

## Scope

- Hero, three offers from the catalog, six capability cards, About, closing call to action and footer.
- The new homepage has a card that links to `/partners`, and starts from the texts of AE-0683.
- Terminal labelled "Illustrative workflow", three scenarios, a pause control, and no unsourced figures. On mobile it comes after the headline and buttons.
- Technologies in four groups. AI: LangGraph, LangChain, RAG, OpenSearch, pgvector, Pinecone, Langfuse. Backend: Python, FastAPI, Node.js, PostgreSQL, Redis. Frontend: TypeScript, React, Next.js, Angular. Cloud: AWS, Kubernetes, Docker, Terraform.
- Work: Alter-Ego, labelled as Pedro's own product, with a "Try Alter-Ego" button. Short cards for the LLM benchmark, Telegram Reels Pipeline and Carona Solidária, linked to GitHub. The benchmark card says one run per model and names no winner.
- Menu: Services, Work, Partners, Blog, About, Book a Call, with a small-screen menu. Carousels are linked from the homepage and footer.

## Non-Goals

- Client names or figures without a source.
- Labs and Insights in the menu.
- Changing the design system.

## Acceptance Criteria

- [x] WHEN the homepage opens THE hero, offers and booking links SHALL be in the server HTML.
- [x] WHEN a visitor chooses an offer THE booking page SHALL open with it selected.
- [x] WHEN reduced motion is on THE terminal SHALL be still; otherwise it SHALL have a pause control.
- [x] WHEN a screen reader reaches the terminal THE page SHALL give one description, not each frame.
- [x] WHEN the page is 375, 768 or 1440 px wide THE text and buttons SHALL be readable without horizontal scrolling, with visible keyboard focus.
- [x] WHEN the menu is used on a small screen THE booking button SHALL stay visible.
- [x] WHEN any menu or card link is followed THE target SHALL exist.
- [ ] WHEN this ticket is merged THE scheduler link SHALL be configured and the owner SHALL have approved the copy and privacy texts.

## Gherkin Scenarios

```gherkin
Feature: Commercial homepage
  Scenario Outline: From an offer to booking
    Given a visitor on the homepage
    When they choose <offer>
    Then the booking page has <offer> selected
    Examples:
      | offer      |
      | assessment |
      | sprint     |
      | fractional |

  Scenario: Reduced motion
    Given a visitor who prefers reduced motion
    When the homepage opens
    Then the terminal shows one still scenario

  Scenario: Headline first on mobile
    Given a 375 px wide screen
    When the homepage opens
    Then the headline and buttons come before the terminal
```

## Affected Areas

- Frontend, Tests

## Dependencies

- Blocks: AE-0675
- Blocked by: AE-0671, AE-0672, AE-0673, AE-0676

## Implementation Plan

1. Update the scenarios that assert today's hero, menu and mobile order.
2. Sections, terminal and menu.
3. Owner approves the preview; merge is the launch.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the commercial site brief, Sprint 1.

### 2026-12-24

Built with the texts the owner approved. External review: two rounds.

## Files Touched

- `frontend/src/app/(public)/(marketing)/`: the homepage sections, the footer and the pages that use it
- `frontend/src/components/layout/`: `public-header.tsx`, `public-menu.tsx`, `home-section-link.tsx`
- `frontend/src/constants/`: `home-sections.ts`, `social.ts`, `service-catalog.ts`
- `frontend/src/app/globals.css`, `frontend/src/components/particle-background.tsx`
- `frontend/src/i18n/locales/en.json`, `pt.json`
- `frontend/tests/features/`, `frontend/tests/e2e/`, the two Playwright configs, `scripts/gherkin_refs_baseline.json`

## Test Evidence

See `.agent/reports/AE-0674.dev-summary.md`.

## QA Report

See `.agent/reports/AE-0674.qa.md`.

## Decision Log

- The approved texts name the carousels only in the footer, which the homepage has, so there is no second link in the page.
- The pause control is a checkbox and the motion is CSS, so both work without JavaScript.

## Blockers

None.

## Final Summary

The homepage, menu and footer sell the consultancy and lead to a booking. The last criterion waits for the owner.
