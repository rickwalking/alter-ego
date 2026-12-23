# AE-0681 — Edit the labels of a drawing

Status: Intake
Tier: T2
Priority: Low
Type: Feature
Area: Cross-cutting
Owner: Unassigned
Agent Lane: developer → qa → release
Parent: AE-0645
Created: 2026-12-23
Updated: 2026-12-23

## Goal

The words written inside a drawing can be corrected like the rest of the slide.

## Problem

The `etiqueta` template writes one to three labels inside its drawings. The editor shows and saves only the title, text
and points, so a slide whose rule was corrected can keep an old label.

## Acceptance Criteria

- [ ] WHEN an editor changes a label in Portuguese or English THE next build SHALL draw it.
- [ ] WHEN a label breaks a claim rule or does not fit THE save SHALL be refused with the field named.

## Non-Goals

- Choosing another drawing.

## Progress Log

- 2026-12-23: found while rehearsing the beta presentation.
