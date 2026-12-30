---
status: proposed
date: 2026-12-30
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0043: News carousels of the autopilot get a found cover

## Context and Problem Statement

Slide 1 of every autopilot carousel shows the creator: their photo, or a generated picture of them (ADR-0027). For news
about a new model, a chip or a law this says nothing about the news. ADR-0042 gave us free photo libraries behind one
search, but the first photo of a search fits in only 5 of 15 subjects. How does a run without a person at the screen get a
cover that is right, or none?

## Decision Drivers

- A wrong picture is worse than none.
- Never a generated picture of a person, and never a person who seems to support something.
- The rules of the libraries, also those about programs.
- The bot may forget the wish, or run an older routine.
- No new model, provider, key or setting. No new column (ADR-0012).

## Considered Options

1. The bot sends a finished picture for every news topic.
2. Take the first photo whose own title or tags say the searched words.
3. Search with several sets of words, let a model that sees describe each photo, and let fixed rules decide.
4. Generate a picture without a person.

## Decision Outcome

Chosen: **option 3**. Option 1 depends on a bot that cannot check licences. Option 2 is what we measured as wrong most of
the time. Option 4 invents a scene for something that happened.

**Who.** `news_analysis` and `pov_news` always, whatever the bot sends. Any other mode only with `cover_search`. An opinion
without it keeps the person's photo. Carousels that people create are not touched.

**Order.** The cover the owner chose; the bot's screenshot of a source; a photo of a library; a designed cover, drawn by
code from shapes and colours. A generated picture that the bot sent is only offered as a button. The run starts no cover
generation (this limits ADR-0027 and AE-0689 to opinions), uses no saved cover and does not need a photo of the person.

**Choosing.** At most two rounds. First the searches of the bot, or those a model writes when there are none. Then, only when
nothing fits, those of the model again. A photo is looked at only when its library says the searched words about it and it
is no drawing. One question shows up to 20 small photos, cut as slide 1 will cut them, to the fast model of the settings,
which takes pictures. The model describes; `may_be_cover` decides: a photo, of the news itself or of its kind, with no
company or product that the news does not name, no recognisable person unless the news names them and they are alone (the model
counts the faces, the code compares), no problem noted, and 6 of 10 or more as a cover. One picture is a sign with a random number. Without that number the answer is dropped, so a model
that cannot see never chooses. Photos of the last 30 covers are not used again.

**Libraries.** Commons, one search after the other as its rules ask, and Pexels when it has a key. Openverse takes about ten
searches a day from everybody without credentials, so a run asks it once and only in the second round. **Pixabay is never
asked**: it says that its interface is for real requests of people. NASA and the museum are left out, because their
collections do not show technology news and NASA has rules of its own on covers and staff.

**Rights.** `PhotoShelf.take` reads the licence again before a photo is used. The credit is on slide 1, in the language of the
slide, and goes away only with the photo. The review names the author, the licence and the page. For a company it carries the
note on rights that the editor asks a person to confirm, so approving is that confirmation.

**The owner.** The review has buttons for another photo (three changes at most), a designed cover and, for a person who has
one, their own photo. A tap changes slide 1 and sends a new review. Nothing publishes by itself.

### Consequences

- Good, because the news is on the cover, and the credit and the licence are part of it.
- Good, because the bot can forget everything and the result is still a cover without a generated person.
- Good, because a failing library or model costs nothing but the photo.
- Bad, because free libraries have few photos of new products: many runs end with a designed cover.
- Bad, because a run waits up to 150 seconds longer for its start.
- Bad, because a model may still misread a photo. The owner sees it before anything is published.
- Neutral: the picture for slide 1 is still generated with the others and not shown, as with a cover of the bot today.

### Confirmation

`tests/features/found_covers_ae0813.feature`. The measurement on real news is in the ticket.

## More Information

- [Contract for the scout](../architecture/grokbot-found-covers.md)
- [ADR-0024](0024-grok-cover-asset.md), [ADR-0027](0027-grok-cover-from-library-photos.md),
  [ADR-0042](0042-photo-libraries-behind-one-search.md)
