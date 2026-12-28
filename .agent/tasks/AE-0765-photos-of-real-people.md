# AE-0765 — Photos of real people and places in the slide editor

Status: Review
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0765-real-photos
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A person puts a photo of a real person or place on a slide without leaving the editor, and its author is named.

## Problem

- A carousel about a known person can only show a drawing or a photo somebody already has.
- A photo found on the web usually may not be published, and its author is seldom named.

## Scope

- A search in Wikimedia Commons, beside the other places a picture can come from.
- Only photos that may be changed and used commercially and ask for no more than a credit.
- The author and the licence along the side of the slide, in both languages.
- In a company, a confirmation about the rights of the person on the photo.

## Non-Goals

- Photos under a share-alike licence.
- Drawing real people with a model. A photo of others is never sent to one.
- Cutting a person out, a logo in a circle, a quote card.
- A place for a picture on the slides of a company whose template has none.

## Acceptance Criteria

- [x] WHEN a person searches for a name THEN only photos under CC BY, CC0 or in the public domain SHALL come, each with
  its author and licence.
- [x] WHEN one is put on a slide THEN the slide SHALL name the author and the licence, and the carousel SHALL keep a copy.
- [x] WHEN a page saves the look without the author or with another THEN the kept author SHALL stand.
- [x] WHEN the photo goes to another carousel THEN its author SHALL go with it.
- [x] WHEN a colour or another picture takes its place THEN no author SHALL be named.
- [x] WHEN the carousel is of a company THEN the photo SHALL be refused until the person confirms the note on rights.
- [x] WHEN the licence changed or Commons does not answer THEN the person SHALL be told and nothing SHALL be kept.
- [x] WHEN Commons is asked THEN it SHALL learn the words and the address of the installation, and nothing of the person.
- [x] WHEN a slide has no such photo THEN it SHALL be drawn as before.
- [x] Seen on the live site: search, credit in both languages, undo, and the refusal in a company. The tick box in the page
  was not seen there, because no company carousel shows a picture yet.

## Gherkin Scenarios

- `backend/tests/features/real_photos_ae0765.feature`
- `frontend/tests/features/real-photos-ae0765.feature`

## Implementation Plan

- Ask Commons from the server, also for the small photos, and check every licence there.
- Keep the credit beside the photo, and write it into the look on every save.
- Draw it from the look, so the editor and the final files show the same.

## Decision Log

- 2026-12-28: the owner chose no share-alike photos, the credit on the slide, companies with a clear warning, and the
  address of the site as the contact Commons asks for.
- The credit says that the photo was edited: a slide cuts it and shades it, and the licence asks to say so.
- An author whose name does not fit on the slide is left out of the search, unless the licence asks for no credit.
- The licence is read again when the photo is taken; what the page says about it counts for nothing.
- The search of Commons is often busy, so it is asked up to five times within about ten seconds.

## Progress Log

- 2026-12-28: built, and tried with real photos on a local copy.
- 2026-12-28: tested by a second session on its own copy; a name of signs alone now finds nothing.

## Files Touched

- `backend/src/rag_backend/modules/slide_editor/` (photos, commons_photos, photo, pictures)
- `backend/src/rag_backend/api/routes/carousels/slide_editor_photos.py`, `slide_editor_library.py`, `slide_editor.py`
- `backend/src/rag_backend/domain/models/slide_look.py`, `application/services/carousel_template/look_css.py`
- `frontend/src/modules/slide-editor/` (photo-search, photo-form, photo-grid, picture-dialog, use-pictures)

## Test Evidence

- `backend/tests/unit/modules/slide_editor/test_commons_photos_ae0765.py`
- `backend/tests/integration/test_real_photos_ae0765.py`
- `frontend/src/modules/slide-editor/slide-photos.test.tsx`
