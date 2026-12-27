# AE-0751 — A carousel without files does not look ready

Status: Intake
Tier: T2
Priority: Medium
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: none yet
Created: 2026-12-27
Updated: 2026-12-27

## Goal

The review and publish page never offers to approve or publish a carousel whose files were not made.

## Problem

- When the export of the files failed, the state still answers "waiting for a person". The page shows "Slide ainda não renderizado", no points to look at and an open "Aprovar". After the approval it offers "Publicar agora" and PDFs that do not exist. The server refuses to put it on the site, so nothing broken goes public there.
- For 0.1 to 0.2 seconds after loading, the first step with its start buttons shows for a carousel that is already in review.
- "Layout dos Slides" shows English names and emoji on the Portuguese page.

## Scope

- While the files are missing, say so in place of the approval and of the channels, with an action that makes them.
- A loading sign until it is known which step the carousel is at.
- Portuguese names without emoji in "Layout dos Slides".

## Acceptance Criteria

- [ ] WHEN the files of a carousel were not made THEN the page SHALL say so, offer to make them, and keep the approval and the channels closed.
- [ ] WHEN the files are made THEN the approval SHALL open without a reload.
- [ ] WHEN a carousel in review is opened THEN the first step SHALL not show, not even for a moment.
- [ ] WHEN the page is in Portuguese THEN the layout names SHALL be in Portuguese.

## Gherkin Scenarios

- To be written with the change.
