# AE-0753 — Publish a carousel on LinkedIn

Status: Intake
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: none yet
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person publishes an approved carousel as a document on their own LinkedIn profile, now or at a set time, from the review and publish page.

## Facts

- Products of the LinkedIn app: "Share on LinkedIn" (`w_member_social`) and "Sign In with LinkedIn using OpenID Connect" (`openid profile`). The member id comes from `/v2/userinfo`.
- `POST /rest/documents?action=initializeUpload` with owner `urn:li:person:{id}`, upload the PDF, wait for `AVAILABLE`, then `POST /rest/posts` with `content.media`. Headers `Linkedin-Version` and `X-Restli-Protocol-Version: 2.0.0`. At most 100 MB and 300 pages.
- The text of a post uses LinkedIn's "little text" format, so reserved characters are escaped.
- Only `PUBLISHED` posts can be created: the schedule is ours.
- An access token lasts 60 days and cannot be renewed without a person.

## Scope

- Connect and disconnect a profile, for each company on its own. Redirect address: `https://marinssolutions.com/connect/linkedin`, a page that hands `code` and `state` to the API, because the sign-in cookie is `SameSite=strict`.
- Secrets `LINKEDIN_CLIENT_ID` and `LINKEDIN_CLIENT_SECRET`. Without them, or without a connection, the three manual steps stay.
- Publish now and scheduled, with the language and the text shown first.
- How long the connection still lasts, and a warning before it ends.

## Non-Goals

- Company pages: they need another permission of LinkedIn.

## Acceptance Criteria

- [ ] WHEN nobody pressed or scheduled THEN nothing SHALL be published.
- [ ] WHEN a person comes back from LinkedIn THEN the `state` SHALL belong to them and their company, and work once.
- [ ] WHEN a token is stored THEN it SHALL be encrypted, and no log SHALL hold it.
- [ ] WHEN a company has no connection THEN it SHALL see the manual steps and never the connection of another company.
- [ ] WHEN a person presses twice or an answer is lost THEN the carousel SHALL not be posted twice.
- [ ] WHEN the connection ended or LinkedIn refuses THEN the page SHALL say so and offer the manual steps.
- [ ] WHEN the connection ends within ten days THEN the page SHALL say so.

## Gherkin Scenarios

- To be written with the change.
