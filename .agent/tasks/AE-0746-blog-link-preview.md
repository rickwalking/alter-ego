# AE-0746 — A shared blog post shows its picture and its text

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Frontend
Owner: Unassigned
Branch: fix/ae-0746-blog-link-preview
Created: 2026-12-27
Updated: 2026-12-27

## Goal

The link to a public blog post has a preview with its picture and a description.

## Problem

- The address of the preview picture started with `http://localhost:3000`, so no other service could load it. The site never told Next.js its public address.
- A post without an excerpt had no description at all.
- "Deslize →" stood under the title of every post. It belongs to a carousel.

## Scope

- The personal site gives its public address as the base of page metadata.
- A post without a subtitle is described by its first whole sentences.
- A post has one title, in Portuguese. The preview is Portuguese too, unless the address names a language.
- The hint to swipe is gone from blog posts. The carousel viewer keeps its own.

## Non-Goals

- A focus point for the blog cover.
- An English title for a post.

## Acceptance Criteria

- [x] WHEN a post is shared THEN the address of its picture SHALL start with the public address of the site.
- [x] WHEN a post has no subtitle THEN its description SHALL be its first sentences without markup.
- [x] WHEN a post is opened THEN nothing SHALL tell the reader to swipe.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `frontend/tests/features/blog-link-preview-ae0746.feature`

## Progress Log

- 2026-12-27: found on three published posts; fixed and tested.
