# AE-0729 — Say when a requested rewrite lowers a slide's score

Status: Intake
Tier: T2
Priority: Low
Type: Feature
Area: Backend, Frontend
Owner: Unassigned
Branch: TBD
Created: 2026-12-26
Updated: 2026-12-26

## Goal

A person who asks for a rewrite knows when the new text is worse than the one it replaced.

## Problem

In one live test a rewrite asked for simpler words. It followed the request, but the voice score of three slides fell (77 to 70, 74 to 60, 72 to 66) and one rose (72 to 79). The old text was gone, and nothing compared the two.

## Scope

- Measure first: ten rewrites with different requests, the scores before and after.
- If scores fall often, show both and offer the older text of a slide back.

## Non-Goals

- Keeping the older text without asking: the person asked for the change.

## Acceptance Criteria

- [ ] To be written after the measurement.

## Progress Log

- 2026-12-26: one sample from a live test. Not planned until it is measured.
