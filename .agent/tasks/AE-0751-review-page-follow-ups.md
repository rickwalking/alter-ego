# AE-0751 — A carousel without files does not look ready

Status: In Development
Tier: T2
Priority: Medium
Type: Bug
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0751-files-missing
Created: 2026-12-27
Updated: 2026-12-27

## Goal

The review and publish page never offers to approve or publish a carousel whose files were not made.

## Problem

- When the export of the files failed, the state still answers "waiting for a person". The page shows "Slide ainda não renderizado", no points to look at and an open "Aprovar". After the approval it offers "Publicar agora" and PDFs that do not exist. The server refuses to put it on the site, so nothing broken goes public there.
- For 0.1 to 0.2 seconds after loading, the first step with its start buttons shows for a carousel that is already in review.
- "Layout dos Slides" shows English names and emoji on the Portuguese page.
- A point of the reviewer is in English on the Portuguese page: "PT: Only 2 slides speak in the first person; write at least 3".
- The web server allows 10 requests a second for each address, with 20 at once. Eight pages opened together got 503 for most pictures; two people in one office could meet it.

## Scope

- While the files are missing, say so in place of the approval and of the channels, with an action that makes them.
- A loading sign until it is known which step the carousel is at.
- Portuguese names without emoji in "Layout dos Slides", and Portuguese points of the reviewer.
- A limit that leaves room for a few people behind one address, at least for pictures.

## Acceptance Criteria

- [ ] WHEN the files of a carousel were not made THEN the page SHALL say so, offer to make them, and keep the approval and the channels closed.
- [ ] WHEN the files are made THEN the approval SHALL open without a reload.
- [ ] WHEN a carousel in review is opened THEN the first step SHALL not show, not even for a moment.
- [ ] WHEN the page is in Portuguese THEN the layout names and the points of the reviewer SHALL be in Portuguese.
- [ ] WHEN making the files breaks off THEN the page SHALL say so at once and SHALL offer it again.
- [ ] WHEN a slide stops the files THEN the editor SHALL open, name the slide and make the files with the next save.
- [ ] WHEN new files of a finished carousel could not be made THEN the approval SHALL wait for them.
- [ ] WHEN three people open a review page at once from one address THEN every picture SHALL load.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/review_without_files_ae0751.feature`
- `frontend/tests/features/review-without-files-ae0751.feature`
