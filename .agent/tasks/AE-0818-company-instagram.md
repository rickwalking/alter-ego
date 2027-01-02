# AE-0818 — Each company connects its own Instagram

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full Stack
Owner: Unassigned
Branch: feat/ae-0818-company-instagram
Created: 2027-01-02
Updated: 2027-01-02

## Goal

A company connects its own Instagram account in its studio, with a token of its own Meta app, and publishes its approved carousels there: now, at a time, or by themselves after the approval. No company, and no mistake, reaches the account of another or the owner's.

## Problem

Only the owner's carousels can be published. A company downloads the files and posts them by hand.

## Scope

- A page with a guide, one field for the token, a check that shows the account before it is saved, and the ways to replace and remove it.
- Two new tables: the connection, with the token encrypted, and the publication of a carousel.
- Publishing now, at a time, and automatically after the approval, in the final review.
- The renewal of each company's token, and a notice in its studio when it needs attention.
- The pictures of a company's carousel, for Instagram only and only while it is published.
- The knowledge page says that the used parts of a document go to the AI service, and asks for no personal data of customers.

## Non-Goals

- A shared Meta app, a sign-in button, or Meta's review of an app of ours.
- LinkedIn and Facebook. The tables name the channel, so that they can follow.
- Publishing for companies whose claims are checked or approved by an insurer: AE-0819.
- Statistics of a company's posts.
- Any change to the owner's publishing, schedule, Telegram approval, autopilot or statistics.

## Acceptance Criteria

- [x] WHEN a person of a company pastes a token THEN the studio SHALL show whose account it is before anything is saved, and SHALL say in plain words when it is expired, lacks the permission, is of a personal account, is of another kind, or when Instagram does not answer.
- [x] WHEN a token is stored THEN it SHALL be encrypted, and it SHALL NOT be in an answer of the API, a log, an error, an event or an address that is logged.
- [x] WHEN a person of company A reads, replaces, removes or uses a connection THEN it SHALL be A's. What is B's SHALL answer like something unknown.
- [x] WHEN a company has no connection THEN nothing SHALL be published for it, also when the owner's token is there, and no request to Instagram SHALL be made.
- [x] WHEN a connection is made or replaced THEN who did it and when SHALL be stored and shown.
- [x] WHEN a carousel is published for a company THEN it SHALL be that company's own, approved in the final review, made since companies can publish, and allowed by the profile.
- [x] WHEN a company's profile checks claims or asks for an insurer's approval THEN the server SHALL refuse to publish, and the page SHALL say why.
- [x] WHEN the company did not turn on automatic publishing THEN nothing SHALL go out unless a person asks. WHEN it does THEN what was approved before SHALL NOT go out by itself.
- [x] WHEN an answer is lost, the server stops, or two processes work at once THEN a carousel SHALL NOT be posted twice.
- [x] WHEN the renewal of one company fails THEN the others SHALL be renewed, and that company SHALL be told.
- [x] WHEN nothing is being published THEN the pictures SHALL have no public address.
- [x] WHEN the owner publishes THEN everything SHALL be as before.
- [x] The pages SHALL work at phone width, in the light and the dark look, in Portuguese and English.
- [ ] Live: a company connects its account and a carousel appears there.

## Gherkin Scenarios

- `backend/tests/features/company_instagram_ae0818.feature`
- `frontend/tests/features/company-instagram-ae0818.feature`

## Implementation Plan

- The tables, the connection, the guards, the publication with its pictures, the worker, the renewal, the page, the block in the final review, the notice.

## Decision Log

- 2027-01-02: each company makes its own Meta app and token. This is the owner's decision. The way out is separate from the owner's: see ADR-0044.
- 2027-01-02: the existing key for credentials is used, so no new secret is needed. Without that key the page says that it is not available.
- 2027-01-02: the pictures. A carousel's pictures are served publicly only when the carousel is public, and a company's never is. Instagram takes an address and no file, so:
  - A publication gets a key of 256 random bits, and the address holds it. Only its hash is stored.
  - It works for one hour at most, only for that approved carousel, and only while it is being published. It gives the final pictures as JPEG and nothing else.
  - It may not be kept by a cache or listed by a search engine.
  - The key is in the address, so it is in the access logs. It has stopped working by the time the post is out.
- 2027-01-02: publishing is allowed for carousels of studio companies made from now on. Each carousel keeps the profile it was made with, and the older ones say that they are not published. Their page says so and offers the files.
- 2027-01-02: a company with claim rules may connect, and the server refuses to publish. This also holds for a company that is made in the studio, as soon as its profile has such a rule.
- 2027-01-02: every person of a company may connect, because a company has one role. Who did it and when is stored.
- 2027-01-02: the owner's own account is refused as a company's connection, so that it cannot be connected by mistake.
- 2027-01-02: after a server stops in the middle of a post, the next attempt comes about 30 minutes later. An attempt may take 20 minutes, and another one must never start beside it.

## What Meta's pages say, and what they do not

Read on 2027-01-02: creating an app, the Instagram API with Instagram login, publishing, the limits, and the renewal of tokens. Confirmed there: the account must be professional; the token is made in the app's dashboard and lasts 60 days; it can be renewed when it is a day old; an account of one's own needs no review of the app; pictures must be JPEG.

Not confirmed:

- Whether posts made with an app that is not published are seen by everybody. Look at the first post from another account.
- Whether the account has to accept an invitation to the app in every case.
- The daily limit: one page says 50 posts, another 100. The studio asks Instagram for the number that is left.
- The exact error for a missing permission. The studio tries a harmless question that needs the permission.
- The names of the menus, which Meta changes. The guide links to the official page.
- Some Pages need an authorization by Meta to publish, and the pages do not say how to see that in advance.

## Progress Log

- 2027-01-02: built, and looked at in a browser with a stand-in for the API. Instagram was not called.

## Files Touched

- `backend/src/rag_backend/modules/company_channels/`, `backend/src/rag_backend/bootstrap/company_channels.py`
- `backend/src/rag_backend/modules/business_profile/company_publication.py`, `backend/src/rag_backend/modules/studio_companies/domain/profile.py`
- `backend/src/rag_backend/modules/autopilot/channel_tools.py`, `backend/src/rag_backend/infrastructure/logging.py`
- `backend/alembic/versions/e9c4a6b2d8f1_company_channels.py`
- `frontend/src/modules/publishing/company-instagram/`, `frontend/src/app/dashboard/instagram/`
- `docs/decisions/0044-a-company-connects-its-own-channel.md`

## Test Evidence

- See `.agent/reports/AE-0818.dev-summary.md`.
