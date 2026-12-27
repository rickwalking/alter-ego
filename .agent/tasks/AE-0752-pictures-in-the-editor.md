# AE-0752 — Choose another picture inside the slide editor

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0752-pictures-in-the-editor
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person gives one slide another picture, from those that exist or from their computer, without leaving the editor.

## Problem

- A picture can only be changed by asking for a new one in a form outside the editor.
- Pictures that were replaced, those of other carousels and the person's own photos cannot be used on a slide.
- The web server refuses every file above 1 MB sent to the API, also for the photo library, although the API accepts 5 MB.

## Scope

- "Trocar imagem" in the look of a slide: pictures of this carousel with the replaced ones, of other carousels of the same company, the person's own photos, or a file (JPEG, PNG, WebP, up to 5 MB).
- The choice is part of the slide's look: only that slide changes, and undo, versions and the approval work as for any change.
- The carousel keeps its own copy, so a slide does not lose its picture when the other carousel changes.
- "Voltar à imagem original".
- Files of up to 5 MB pass the web server.

## Non-Goals

- Asking for a new picture from the editor, with a style: the next ticket. The form for new pictures and the cover link stay until then.
- A picture on a slide whose template has no place for one.

## Acceptance Criteria

- [x] WHEN a person chooses a picture THEN only that slide SHALL show it, in both languages and in the final files.
- [x] WHEN it is undone or the original is asked for THEN the slide SHALL show its own picture again.
- [x] WHEN a person looks for pictures THEN only those of carousels they may open, of the same company, SHALL be found, and choosing another by its address SHALL be refused.
- [x] WHEN a carousel belongs to a company THEN the photos of the personal library SHALL not be offered.
- [x] WHEN a file is sent THEN it SHALL be checked, written anew and lose its hidden data.
- [x] WHEN a slide with a chosen picture never got its own THEN its files SHALL count as complete.
- [x] WHEN a carousel has no chosen picture THEN its slides and files SHALL stay exactly as they were.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/slide_pictures_ae0752.feature`
- `frontend/tests/features/slide-pictures-ae0752.feature`

## Notes

- The small pictures come inside the answer. One request each would pass the limit of the web server.
