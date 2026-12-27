# AE-0750 — A carousel can be taken off the site

Status: In Development
Tier: T2
Priority: High
Type: Bug
Area: Backend, Frontend
Owner: Unassigned
Branch: feat/ae-0749-review-publish-page
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person can take a published carousel off the public site and keep the carousel.

## Problem

- `POST /api/carousels/{id}/publish` puts a carousel on the site. There is no way back.
- The only way to remove it is `DELETE /api/carousels/{id}`, which removes the carousel itself.
- Blog posts can be taken off the site (`/blog-posts/{id}/unpublish`), carousels cannot.
- The new review and publish page shows "Tirar do site", so it needs this.

## Scope

- An endpoint that takes the carousel off the site, with the same access rules as publishing.
- "Tirar do site" in "Site e blog" of the review and publish page, with a confirmation. "Publicar no site" is offered again afterwards.
- The page says what stays online: a blog post made from the carousel and what is already on Instagram or LinkedIn.

## Non-Goals

- Removing posts from Instagram or LinkedIn. Deleting the carousel. Taking the blog post off as well.

## Acceptance Criteria

- [ ] WHEN a person takes a carousel off the site THEN the public list, its public page and the sitemap SHALL not show it, and a visitor SHALL get "not found".
- [ ] WHEN it is off the site THEN the texts, pictures, files, approval and versions SHALL stay as they were.
- [ ] WHEN it is published again THEN it SHALL be back at the same address.
- [ ] WHEN an Instagram post is scheduled THEN taking the carousel off the site SHALL not make that post fail.
- [ ] WHEN a blog post was made from the carousel THEN it SHALL stay online with its pictures.
- [ ] WHEN the carousel is already off the site THEN a second request SHALL change nothing and not fail.
- [ ] WHEN a person may not publish this carousel THEN they SHALL not be able to take it off the site.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/carousel_off_the_site_ae0750.feature`
- `frontend/tests/features/review-publish-page-ae0749.feature`

## Notes

- A blog post made from a carousel was readable only while the carousel was public. It now stays when a person takes the carousel off. A carousel that was never on the site keeps its post private.
- A due Instagram post used to put its carousel on the site. It leaves one that a person took off where it is.
- The finished slide pictures still open by their direct address, because Instagram fetches a scheduled post from there. The confirmation says so.
- The sitemap is cached for one hour, so it can name the address up to an hour longer.
- New table `carousel_site_removals` (who and when). The backend creates it at startup.
