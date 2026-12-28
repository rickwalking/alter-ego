---
status: proposed
date: 2026-12-28
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0039: Browsers keep pictures by version, and small places get small copies

## Context and Problem Statement

Every picture was read from the storage again each time it was shown: studio slides said `no-store`, and thumbnails of 76
pixels loaded the whole slide (1.1 MB on average). Public slides were the opposite: kept for a year under an address that
stayed the same when a slide was made again. How do browsers keep pictures without ever showing an old or a private one?

## Decision Drivers

- A picture that was made again is shown at once.
- Studio pictures never reach a shared cache, and access is checked on every request that reaches the server.
- A carousel taken off the site leaves shared caches soon. There is no key to purge Cloudflare.
- Production runs no migrations, and its disk already holds 24 GB of output.
- Instagram gets the newest JPEG at an address it accepts.

## Considered Options

1. Short times (a minute) on every picture.
2. The version of the file in the address, checked by the server, and small copies on disk.
3. An image service or the Next.js optimizer in front of the storage.

## Decision Outcome

Chosen: **option 2**. Option 1 still reads everything again on each visit. In option 3 the optimizer asks the backend
without the person's session, so it cannot get studio pictures, and it answers `public`.

**The version** is the write time and the size of the file (`?v=`). The routes and the addresses find the file with the same
functions, so the version is always that of the file that is sent. Nothing is stored in the database.

| Address | Studio, drafts, companies | Public |
|---|---|---|
| With the present version | `private, max-age=31536000, immutable` | `public, max-age=604800, s-maxage=300, immutable` |
| Without one, or with an old or invented one | `private, no-cache` | `public, no-cache` |

- The second row sends the present picture with an `ETag`, and a 304 without a body when the browser has it. So an address
  with a wrong version never holds on to a picture.
- A library photo, a saved cover and a blog picture have an address that names the content itself. They need no version.
- One answer, `PictureResponse`, does this for every route, after the route has checked who asks. A 304 is therefore only
  sent to somebody who may see the picture.

**Small copies** are WebP, 264 and 640 pixels wide (`?w=`). Any other width is refused with 422. A copy is made when it is
first asked for, one at a time per process, written beside its place and then moved there. It lies in `.small` next to the
pictures and carries the time of its picture: when the times differ, it is made again in the same place. There are at most two
copies per picture, and they go with it. When one cannot be made, the whole picture is sent and not kept.

**Instagram** keeps the plain `slide-images/pt/slide_N.jpg` addresses, which have no version and so are always asked for again.

### How long a removed picture can still be seen

- In a shared cache such as Cloudflare: **5 minutes** (`s-maxage=300`).
- In the browser of somebody who already saw it: **7 days**, plus up to those 5 minutes.
- `slide-images` and the Story picture of a carousel that was once on the site still answer after it is taken off, as
  before: a scheduled Instagram post needs them. The pages and `images/` answer 404.
- Copies from before this change were allowed to stay for a year at addresses without a version. The pages no longer use
  those addresses, but Instagram does: Cloudflare may still hold an old file there until it drops it by itself.

### Consequences

- Good: a second visit loads no pictures, and thumbnails are about one hundredth of the slide.
- Good: old addresses keep working.
- Bad: two people who share one browser profile share its cache. Somebody who knows the exact address could see a picture the
  other one loaded. The studio never names it to them.
- Bad: small copies of earlier versions of a carousel stay until the carousel is deleted, like the versions themselves.
- Neutral: the pictures have their own limit of 300 requests a minute per address (it was 20), because a review page now
  loads small and large ones. nginx still limits them to 30 a second.
