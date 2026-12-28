# AE-0770 — Keep pictures in the browser, and send small ones where small ones are shown

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0770-image-caching
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A picture is loaded once and again only when it was made again, and a thumbnail does not load a whole slide.

## Problem

- Studio pictures said `no-store`, editor pictures one minute, library pictures nothing: each visit read them from the storage.
- Public slides stayed for a year at an address that did not change when a slide was made again.
- The live proxy forbade browsers to keep even the built files of the site.
- Thumbnails of 76 pixels loaded slides of 1.1 MB on average.

## Scope

- A version in each picture address, one shared answer with ETag and 304, and small WebP copies in two widths.
- Both proxy configs: built files a year, optimized images as Next.js says, pages and API as before.
- ADR-0039.

## Non-Goals

- Purging Cloudflare.
- The picture dialog of the editor: its small pictures are data addresses (`small_picture`, being raised to 264x330 in
  AE-0768). It can move to `?w=264` later; that width covers 264x330.
- The workflow board: it shows no pictures.

## Acceptance Criteria

- [x] WHEN a picture is asked for at its present version THEN the browser SHALL be allowed to keep it.
- [x] WHEN the version is missing, old or invented THEN the present picture SHALL be sent and SHALL be asked for each time.
- [x] WHEN the browser names the picture it has THEN the answer SHALL be 304, only after the access check.
- [x] WHEN a slide is made again THEN its address and its small copies SHALL change.
- [x] WHEN a picture is not public THEN no answer SHALL say public.
- [x] WHEN another width or a path outside the pictures is asked for THEN it SHALL be refused and nothing written.
- [x] WHEN Instagram reads a slide THEN it SHALL get the newest JPEG at a plain address.

## Gherkin Scenarios

- `backend/tests/features/picture_caching_ae0770.feature`
- `frontend/tests/features/picture-caching-ae0770.feature`

## Decision Log

- 2026-12-28: the version is the write time and size of the file, not a hash: no file has to be read to name it, and no
  column is needed.
- 2026-12-28: public pictures stay a week in a browser and five minutes in a shared cache (ADR-0039).
- 2026-12-28: Instagram's addresses stay plain, without `?v=`.
- 2026-12-28: pictures got their own request limit; with small and large ones the old limit of 20 a minute would be reached.

## Progress Log

- 2026-12-28: implemented.

## Files Touched

- `backend/src/rag_backend/api/picture_response.py`, `application/services/pictures/`,
  `application/services/carousel/picture_files.py`, the picture routes, the public list
- `frontend/src/lib/carousel-media-url.ts`, the thumbnails, `frontend/next.config.ts`
- `nginx/nginx.conf`, `nginx/nginx.conf.ssl`

## Test Evidence

See `.agent/reports/AE-0770.dev-summary.md`.
