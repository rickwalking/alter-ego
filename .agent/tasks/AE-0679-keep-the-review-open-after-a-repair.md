# AE-0679 — Keep the content review open after an automatic repair

Status: Intake
Tier: T1
Priority: Medium
Type: Bugfix
Area: Backend
Owner: Unassigned
Agent Lane: developer → qa → release
Parent: AE-0645
Created: 2026-12-23
Updated: 2026-12-23

## Goal

After "Fix issues automatically" changes a slide, the editor can approve or request changes without another step.

## Problem

Saving a repaired slide writes the workflow checkpoint, and that write drops the open review. The page then reads
the status of the step before (`approved`), disables both buttons and offers only "Retry", which opens the review again
without a new draft. `repair_company_slides` reopens the review for a company's carousel; a personal carousel still
needs the extra click.

## Acceptance Criteria

- [ ] WHEN the repair changes a slide of a personal carousel at the content step THE review SHALL still be open, with no
  model call and the same slides.
- [ ] WHEN the autopilot repairs a gate THE run SHALL continue as today.

## Non-Goals

- What the repair changes.

## Progress Log

- 2026-12-23: found while rehearsing the beta presentation.
