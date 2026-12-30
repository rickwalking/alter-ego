# AE-0812 — More free libraries of photos in the slide editor

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Full-stack
Owner: Unassigned
Branch: feat/ae-0812-more-photo-sources
Created: 2026-12-30
Updated: 2026-12-30

## Goal

One search shows photos of several free libraries, so a person finds a good one for more subjects than Wikimedia Commons has.

## Problem

- Commons is strong on people and places, and weak on business, health, family and feelings.
- Its search is often busy, and then the editor shows nothing.

## Scope

- One search in every library at once, a filter by library, and a note when one of them does not answer.
- Without a key: Openverse, NASA and the Cleveland Museum of Art, beside Commons.
- With a key, and unseen until it is set: Pexels and Pixabay.
- One service that a program can use without an editor or a request (for AE-0813).

## Non-Goals

- The autopilot that chooses a photo (AE-0813).
- Accounts and keys: the owner makes them.
- Photos under a share-alike, non-commercial, no-changes or unknown licence.

## The libraries, as read on 2026-12-30

| Library | Key | Licence: changes, commercial, posts | Credit | Own copy | Limits | Sizes | Words | Here |
|---|---|---|---|---|---|---|---|---|
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) | no | per file; only CC BY, CC0, public domain taken | per licence | yes | busy at times | original | many languages | had it |
| [Openverse](https://docs.openverse.org/terms_of_service.html) ([API](https://api.openverse.org/v1/)) | no; free registration for more | per file, to be checked by us | per licence; say "made using Openverse" | yes | without registration 10 searches a day | Flickr 1024 px, rawpixel 1300 px | best in English | added |
| [NASA](https://www.nasa.gov/nasa-brand-center/images-and-media/) ([API](https://images-api.nasa.gov)) | no | its own pictures are free; no endorsement, no emblem, no staff in ads | NASA | yes | none named | original | English | added |
| [Cleveland Museum of Art](https://www.clevelandart.org/open-access-api) | no | CC0 | none, we name the museum | yes | none named | up to 3400 px | English | added |
| [Pexels](https://www.pexels.com/api/documentation/) ([licence](https://www.pexels.com/license/)) | yes; **new keys are paused** | yes; no endorsement | when possible, and a link | the licence allows it | 200 an hour, 20,000 a month | original | Portuguese | built, off |
| [Pixabay](https://pixabay.com/api/docs/) ([licence](https://pixabay.com/service/license-summary/)) | yes, free account | yes; not misleading | show where results are from | asked for | 100 a minute, keep answers 24 h | 1280 px with a usual key | Portuguese | built, off |
| [Unsplash](https://help.unsplash.com/en/articles/2511245) | yes | yes | photographer and Unsplash | **no**, pictures must stay on its servers | not looked up | original | English | cannot be used |
| [The Met](https://metmuseum.github.io) | no | CC0 | none | yes | 80 a second | original, size not told | English | no: one request per object, and Commons has its open pictures |
| [Art Institute of Chicago](https://api.artic.edu/docs/) | no, asks for a contact | CC0 | none | yes | not looked up | not looked up | English | no: refused our generic name (403) |
| [Library of Congress](https://www.loc.gov/apis/) | no | rights differ and are written as text | varies | not looked up | not looked up | varies | English | no: refused our generic name (403) |
| [Smithsonian](https://www.si.edu/openaccess/devtools) | yes | CC0 | none | yes | not looked up | original | English | no: needs a key, and little for these subjects |
| [Europeana](https://apis.europeana.eu/) | yes | per file | per licence | not looked up | not looked up | varies | many languages | no: needs a key, mostly historical |
| [Wellcome Collection](https://developers.wellcomecollection.org/) | no | CC BY, CC0, public domain | per licence | yes | 50 large pictures in 5 minutes | original | English | no: no safe setting, clinical pictures |

For Brazil: photos of the Senate and of Agência Brasil are in Commons and, through Flickr, in Openverse. No other library
with an interface for programs and clear licences was found.

## Acceptance Criteria

- [x] WHEN a person searches THEN every library SHALL be asked at once, and each photo SHALL show its library, author and licence.
- [x] WHEN one library is slow or fails THEN the photos of the others SHALL come, and the person SHALL see which gave nothing.
- [x] WHEN a photo is in two libraries THEN it SHALL be shown once.
- [x] WHEN a person asks for more THEN each library SHALL go on where it stopped.
- [x] WHEN a person writes in Portuguese THEN the libraries in English SHALL be asked in English.
- [x] WHEN a photo is shown and again when it is taken THEN the server SHALL check its licence.
- [x] WHEN a free photo has no author THEN the slide SHALL name the library it is from.
- [x] WHEN a library has no key in the settings THEN nobody SHALL see it and no photo of it can be taken.
- [x] WHEN a new library is asked THEN it SHALL learn the words and a generic name of the program only.
- [x] WHEN the carousel is of a company THEN the note on rights SHALL be confirmed as before.
- [x] WHEN a program searches and takes a photo THEN it SHALL need no editor and no request.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/more_photo_sources_ae0812.feature`
- `frontend/tests/features/more-photo-sources-ae0812.feature`

## Measurement (2026-12-30)

Fifteen subjects in Portuguese. "Photos" is the number in the first answer. "Good" is how many of the first twelve fit the
subject, judged by eye by the developer, so it is an opinion. "Before" is Commons alone with the old search. "Now" is without
Openverse. "With Openverse" is an earlier run of the same day; only five subjects were asked, for its ten searches a day.

| Subject | Photos before | Photos now | Good before | Good now | Good with Openverse | First photo fit for a cover |
|---|---|---|---|---|---|---|
| reunião de negócios | 17 | 39 | 9 | 7 | Commons was busy | no: a hall with real people |
| planejamento financeiro | 21 | 44 | 0 | 0 | - | no: portrait of a politician |
| vacina | 20 | 40 | 5 | 4 | 10 | yes |
| saúde mental | 2 | 26 | 0 | 4 | 5 | no: a plate on a wall |
| pão de queijo | 11 | 11 | 9 | 9 | - | yes |
| café | 22 | 63 | 1 | 4 | 9 | no: a painting |
| feijoada | 22 | 24 | 9 | 9 | - | yes |
| seguro de vida | 15 | 42 | 0 | 0 | - | no: a tower of an insurer |
| família | 18 | 63 | 1 | 2 | 7 | no: portrait from 1929 |
| Avenida Paulista | 23 | 43 | 8 | 8 | - | perhaps: one building |
| Cristo Redentor | 22 | 46 | 8 | 7 | - | perhaps: the statue is far |
| Santos Dumont | 12 | 22 | 12 | 12 | - | yes |
| inteligência artificial | 0 | 20 | 0 | 2 | - | no: a man at a talk |
| painel solar | 17 | 45 | 10 | 11 | - | yes |
| Amazônia | 16 | 47 | 2 | 6 | - | no: a stadium being built |

- Photos: 238 before, 575 now. Good ones: 74 before, 85 now, and 17 more in the four subjects that Openverse answered with Commons.
- NASA and Cleveland help little with these subjects. English words in Commons and Openverse help most.
- Money, insurance and business stay weak without a stock library.
- An answer took 0.5 to 1.3 seconds in the last run, and up to 12 in the runs in which Commons was busy.
- For AE-0813: the first photo fits a cover in 5 of 15 subjects, perhaps in 2 more. A program must look before it takes one.

## Implementation Plan

- `PhotoLibrary` is what each library does; `PhotoShelf` asks them, mixes the answers and takes a photo.
- Small pictures come with the answer from our server, so a browser never calls a library.
- See [ADR-042](../../docs/decisions/0042-photo-libraries-behind-one-search.md).

## Decision Log

- No new column: the credit is kept as before, and its page may now be on the sites of the new libraries.
- Portuguese becomes English through the titles of Wikipedia, which needs no key and no model.
- Unsplash is out: it asks that pictures stay on its servers, and a slide needs its own copy.
- Two photos at most of one series, and drawings, charts and signs after the photos.
- Only the address of the site that Wikimedia asks for is sent, and only to Wikimedia.

## Progress Log

- 2026-12-30: libraries read, built, measured, and seen in a browser on a computer and at 390 pixels, also in a company.
- 2026-12-30: every gate but mutation passed here, and all of them in the pull request.
- 2026-12-30: Pexels and Pixabay were built from their documentation; nobody has tried them with a real key.

## Files Touched

- `backend/src/rag_backend/modules/slide_editor/` (photo_shelf, photo_print, photo_words and one file per library)
- `backend/src/rag_backend/api/routes/carousels/slide_editor_photos.py`, `api/schemas/slide_picture.py`
- `backend/src/rag_backend/infrastructure/config/settings.py`, `domain/models/slide_look.py`
- `.github/workflows/deploy.yml`, `docker-compose.prod.yml`, `backend/.env.example`
- `frontend/src/modules/slide-editor/` (photo-search, photo-grid, photo-sources, photo-prints, use-pictures)

## Test Evidence

- `backend/tests/unit/modules/slide_editor/test_photo_sources_ae0812.py`, `test_photo_shelf_ae0812.py`
- `backend/tests/integration/test_photo_sources_ae0812.py`
- `frontend/src/modules/slide-editor/slide-photo-sources.test.tsx`
