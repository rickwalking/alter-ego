# AE-0705 — Hold the final approval while a required score is below its minimum

Status: Ready
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: TBD
Created: 2026-12-25
Updated: 2026-12-25

## Goal

An approved company carousel has passed its own quality rules.

## Problem

The test carousel scored 69 of 100, with 50 for sources (minimum 80) and 60 for clarity (minimum 70), and could be
approved. The note on clarity still quoted words that a person had already changed.

## Scope

- The final review of carousels of a company. Personal carousels keep their behavior.

## Non-Goals

- The visual editor, which has its own ticket.

## Acceptance Criteria

- [ ] WHILE a required score is below its minimum THE final approval SHALL be refused, naming the score and the slides.
- [ ] WHEN a person changed the text after the score THE carousel SHALL be scored again before the final review.
- [ ] A personal carousel SHALL be approved as before.

## Gherkin Scenarios

To be written before the code, one per criterion.

## QA Checklist

- [ ] Gates of the touched side
- [ ] On production, with the test company

## Progress Log

- 2026-12-25: found while making a carousel for the test company on production; confirmed on screen.
