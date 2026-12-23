# AE-0680 — Review the outline after a send-back from the final review

Status: Intake
Tier: T2
Priority: Medium
Type: Bugfix
Area: Backend
Owner: Unassigned
Agent Lane: developer → qa → release
Parent: AE-0645
Created: 2026-12-23
Updated: 2026-12-23

## Goal

A finished carousel sent back to the outline gets a new outline that a person reviews before any slide is written.

## Problem

A change request after a send-back from the final review to the outline skips the outline review and keeps the slides
of the old outline. AE-0678 left it out on purpose.

## Acceptance Criteria

- [ ] WHEN a finished carousel is sent back to the outline and changes are requested THE new outline SHALL wait for a review.
- [ ] WHEN that outline is approved THE slides SHALL be written from it.

## Non-Goals

- The first outline review, fixed in AE-0678.

## Progress Log

- 2026-12-23: found while rehearsing the beta presentation.
