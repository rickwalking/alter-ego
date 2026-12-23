# AE-0685 — Switch between companies in the dashboard

Status: Ready
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: architect → developer → qa → release
Branch: feat/ae-0685-dashboard-tenants
Kanban Card: TBD
Created: 2026-12-23
Updated: 2026-12-23

## Goal

The owner switches between companies in the dashboard, and has a new test company to try the company studio in.

## Problem

An installation serves one company. Trying the insurance studio needs a second installation.

## Scope

- A list of the companies an installation serves, empty by default.
- A switcher in the dashboard, for administrators.
- A new test company, `seguros-teste`, with the insurance rules.

## Non-Goals

- Logins for a client's people, invitations or per-company roles.
- Creating a company from the dashboard.
- Publishing for a test company.
- Moving a real client into the shared installation.

## Acceptance Criteria

- [ ] With no companies listed, the API, the pages and the personal carousels behave as before.
- [ ] An administrator sees the switcher; other users do not, and a forged choice is refused.
- [ ] Choosing a company changes the brand, the create form and the carousel lists to that company.
- [ ] A new carousel belongs to the chosen company and follows its rules, prompts and visual template.
- [ ] A carousel opened while another company is chosen still follows its own company, and is not listed in the other.
- [ ] A company never reads the owner's documents, persona or writing samples, and the owner never gets the company's.
- [ ] Nothing of a listed company can be published or shown on a public page.
- [ ] The background worker finishes a listed company's carousel under that company's rules.
- [ ] In a browser, a carousel of the test company goes from the brief to the PDF, with stand-in models.

## Gherkin Scenarios

```gherkin
Feature: Companies in one dashboard

  Scenario: Choosing a company
    Given an administrator on an installation that serves a test company
    When the administrator chooses it and creates a carousel
    Then the carousel belongs to the test company
    And it is not in the personal list

  Scenario: A forged choice
    Given a user who is not an administrator
    When a request asks for the test company
    Then it is refused

  Scenario: No companies listed
    Given an installation that lists no companies
    When the owner opens the dashboard
    Then there is no switcher and nothing else changes
```

## Dependencies

- Related: AE-0682, ADR-0032, ADR-0033

## Progress Log

- 2026-12-23: requested by the owner. Written, build started.
- 2026-12-23: built. Backend and frontend tests added, and the test company taken from the brief to the PDF in a browser with stand-in models.

## Decision Log

- 2026-12-23: a company has the create, workflow and password pages. The others show the owner's material and lead to the create screen.
- 2026-12-23: photos, saved covers and palettes have no company, so all of them are the owner's and a company's carousel is refused them.
- 2026-12-23: one installation, administrators only. Real clients keep their own installation (ADR-0033).
