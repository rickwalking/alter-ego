# AE-0706 — Review the closing slide and the sources as they are drawn

Status: Ready
Tier: T2
Priority: Medium
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: TBD
Created: 2026-12-25
Updated: 2026-12-25

## Goal

What a company approves is what the slide says.

## Problem

The review showed "Confira a indicação do seguro" for slide 8 while the finished slide says "Siga @... para entender a sua
apólice". Slide 2 states what the law says and carries no source, because that composition shows the company name instead.

## Scope

- The closing slide in the content and final reviews.
- The source line of slides with several points.

## Non-Goals

- The visual editor, which has its own ticket.

## Acceptance Criteria

- [ ] THE review SHALL show the sentence that the closing slide draws.
- [ ] WHERE a slide with points cites a source THE slide SHALL show it.
- [ ] IF a slide states a rule of law without a source THEN the content step SHALL say so.

## Gherkin Scenarios

To be written before the code, one per criterion.

## QA Checklist

- [ ] Gates of the touched side
- [ ] On production, with the test company

## Progress Log

- 2026-12-25: found while making a carousel for the test company on production; confirmed on screen.
