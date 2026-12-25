---
status: proposed
date: 2026-12-24
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0035: Saved covers, one library per company

## Context and Problem Statement

A cover generated for a carousel ([ADR-0027](0027-grok-cover-from-library-photos.md)) was offered only on that
carousel. Covers of failed carousels were never seen again, and a monthly limit sent every new carousel back to a plain
library photo. How do we offer a cover on later carousels without offering one company's images to another
([ADR-0033](0033-company-tenants-in-one-dashboard.md))?

## Decision Drivers

- A cover of one company is never listed, accepted or picked by another, also for a forged id.
- A cover the owner chose is never replaced by the autopilot.
- Only pictures that are clean enough to reuse are offered.
- Production gets a new column through a one-shot, not Alembic.

## Considered Options

1. A new table of saved covers, copied from the generations.
2. The stored assets themselves, with the company and a hidden mark on each row.
3. Deriving the company of an asset from the carousel it was generated for.

## Decision Outcome

Chosen: **option 2**. `carousel_creator_assets` gains `business_profile_key` (NULL: the personal profile) and `hidden_at`.
Option 3 fails once a carousel is deleted, because its generation keeps no link to it.

- **What is a saved cover.** An asset with the role `cover` that a succeeded generation stored. The prompts ask for a
  picture without text and the slide template draws the headline, so the stored file is clean. Covers sent with a topic
  (a post's picture, a Reel cover) can carry text; no generation made them, so they are not in the library.
- **Whose it is.** A cover takes the company of its carousel. The run that generates it remembers that company, so a carousel
  deleted meanwhile changes nothing; without a known company the image is not stored. The personal library also belongs to one user; a company's
  library is shared inside the company. Listing, showing, hiding, creating, picking, staging, Telegram and the autopilot
  all read through the same shelf, and an id from elsewhere is "not found". A company's own user
  ([ADR-0034](0034-company-logins-in-the-shared-studio.md)) reaches the library of their company only.
- **How often it is used** is counted from slide 1 of the company's carousels, not stored. A failed carousel does not count.
  "Least used" is the fewest carousels, then the longest unused, then the newest.
- **At a monthly limit** the autopilot puts the least used cover on slide 1 through the write of the automatic cover: the
  project lock, the lock-version check, and only while no cover was chosen. The owner's row is locked meanwhile, so two
  carousels started together take different covers.
  A carousel that another change holds is tried again twice, within two seconds; giving up is logged with its reason.
- **Telegram** reuses the review rework: a tap on a saved cover makes a new review version, so an approval of the old
  message is refused.
- **Creating with a saved cover** still binds a library photo under it, which slide 1 shows if the cover is taken off.
- **Deploy.** `scripts/deploy/saved-cover-columns.sh` adds the columns and gives stored covers the company of their carousel.
  It runs before the stack starts and again in the running backend, and can be repeated.

### Consequences

- Good, because no image is copied and the covers already stored are in the library from the first deploy.
- Good, because nothing is generated, so no limit counts a saved cover.
- Neutral, because photos keep belonging to the owner: a company still cannot upload, bind or generate an image, so its library is
  empty until it can.
- Bad, because the use count reads every carousel with a cover of the company; fine for hundreds, to revisit for many
  thousands.

## More Information

- Tickets: AE-0688, AE-0702. Related: [ADR-0024](0024-grok-cover-asset.md), ADR-0027, ADR-0032, ADR-0033.
