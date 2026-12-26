# AE-0710 — Edit the slides as they look

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0707-carousel-editor
Kanban Card: TBD
Created: 2026-12-25
Updated: 2026-12-25

## Goal

Slides are edited in place, on the real drawing, with undo, redo, autosave and versions.

## Problem

Text is edited in long forms, away from the slide, with both languages side by side, and slides are drawn only after approval.

## Scope

- Editor page with the slides in the middle, a strip of slides and a side panel
- Undo, redo, autosave and versions
- Text size and length meter
- Approving and reopening each slide
- Phone layout, Portuguese and English
- Before the final approval and on finished carousels

## Non-Goals

- Moving elements freely
- Kits and uploaded pictures, which come later

## Acceptance Criteria

- [ ] The editor shows the same drawing as the final files, for every template the studio has
- [ ] Undo and redo cover text, size and slide approval; a reload keeps the saved work
- [ ] Two people editing never overwrite each other silently
- [ ] A finished carousel that is reopened keeps its files until it is finished again
- [ ] An approved slide cannot change until it is reopened
- [ ] A carousel nobody edited produces the same files as today
- [ ] A test adds a made-up new company with no settings of its own and proves the feature works for it; no code names a company

## Gherkin Scenarios

```gherkin
Feature: Edit the slides as they look

  Scenario: Typing changes the slide
    Given a slide open in the editor
    When its title is typed over
    Then the drawing shows the new title and it is saved

  Scenario: Undo and redo
    Given two changes
    When undo is used twice and redo once
    Then only the first change is there

  Scenario: Someone else saved first
    Given two people with the same slide open
    When the second one saves an older version
    Then the save is refused and nothing is lost

  Scenario: An approved slide is locked
    Given an approved slide
    When a change is sent
    Then it is refused until the slide is reopened

  Scenario: Text that does not fit
    Given a text above the length of its place
    When the slide is approved
    Then the approval is refused and the text is pointed out

  Scenario: A finished carousel is reopened
    Given a finished carousel
    When a slide is changed
    Then the earlier files stay until it is finished again
```

## Affected Areas

- Backend: draft of the slides, drawing of one slide, versions, final files
- Frontend: editor page
- Database: new table for drafts and versions
- Tests: unit, integration, e2e, feature file

## Dependencies

- Blocks: AE-0709
- Related: AE-0704, AE-0706

## Implementation Plan

1. Decision record
2. Draft, versions and drawing in the backend
3. Editor page
4. Finishing and reopening

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

- 2026-12-25: Written from the approved editor design.
- 2026-12-25: Implemented, backend and page; dev summary in `.agent/reports/AE-0710.dev-summary.md`. Waiting for QA.
