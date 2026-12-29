# AE-0789 — A link the person adds is read, or they are told

Status: Dev Complete
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0789-read-given-links
Created: 2026-12-28
Updated: 2026-12-28

## Goal

The app reads each link a person gives as material. When it cannot, the research step says which link and takes the
text pasted. What the person gave weighs more than pages found by search.

## Problem

- The app, not the model, opens the links, and it did try. In a trial of three carousels Wikipedia answered 429 (too
  many requests) for two of them. The app did not try again.
- Each link was requested twice within a second or so: once for its text, once for its facts.
- Wikipedia says why: it suspects an automated request and points to its robot policy, which asks a program to give
  its name and a contact. The app sends the name of a browser.
- An unread link reached the model as its bare address. One finding said it had only the address. The other was written
  from the model's memory and shown as if the page said it.
- The summary prompt named no language, so a finding came out in English.
- For a wiki page the date shown is the day the page was created and the author is "contributors".

## Scope

- One request per link for text and facts; a busy page (429, 503) is asked again, within the fetch's own time limit.
- Wikipedia and its sister sites get the app's own name and web address, from a setting. Other sites are unchanged.
- The dashboard autopilot waits for the person when a link was not read. The owner's Telegram autopilot does not: its
  links are the scout's.
- An unread link is never sent to a model, never named as a source, and is shown with a box to paste its text.
- The outline is told which texts the person gave and which were found by search.
- Findings are in Brazilian Portuguese, from the text only. A wiki page shows no author and no date.

## Non-Goals

- Reading pages that build their text with JavaScript, or PDFs: the person is told and can paste.
- Company carousels cite by id and keep their own source list.

## Acceptance Criteria

- [x] WHEN a link's page is busy THEN it SHALL be asked again after a pause.
- [x] WHEN a link is read THEN its page SHALL be requested once.
- [x] WHEN a link cannot be read THEN no model SHALL sum it up and the research step SHALL name it.
- [x] WHEN the person pastes the text THEN it SHALL be summed up in the link's place; the other findings SHALL stay.
- [x] WHEN the outline is written THEN the person's material SHALL be marked as the main material.
- [x] WHEN a source is in another language THEN its finding SHALL be asked for in Portuguese.
- [x] WHEN the page is a wiki THEN author and day SHALL be left out.
- [x] WHEN a page of Wikimedia is read THEN the request SHALL name the app and a web address, never an email.
- [x] WHEN a link was not read THEN the dashboard autopilot SHALL stop and say why.
- [ ] Seen with the real writer.

## Gherkin Scenarios

- `backend/tests/features/read_given_links_ae0789.feature`
- `frontend/tests/features/read-given-links-ae0789.feature`

## Decision Log

- 2026-12-28: a wiki's last change is not shown as its date either; it is not a day of publication.
- 2026-12-28: the owner chose the name and the web address the app gives Wikimedia.

## Test Evidence

See `.agent/reports/AE-0789.dev-summary.md`.
