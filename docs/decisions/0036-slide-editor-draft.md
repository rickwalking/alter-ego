---
status: proposed
date: 2026-12-25
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0036: Edit slides on a draft, drawn by the renderer of the final files

## Context and Problem Statement

Slides were edited in long forms, away from the drawing, and were drawn only after an approval. The studio now edits
them in place, with undo, versions and an approval per slide. Where is work in progress kept, who draws it, and when does
it reach the carousel?

## Decision Drivers

- The page shows what the files will show, for every template a studio has.
- Two people never overwrite each other silently.
- A finished carousel keeps its files until its slides are finished again.
- A carousel nobody edits produces the same files as before.
- One set of rules: the length contract, blocked phrases, sources and the slop gate stay where they are.

## Considered Options

1. Write every keystroke to the carousel's slides and mark the files as stale.
2. A draft next to the carousel, drawn by the server with the final renderer.
3. A draft in the browser with a second renderer written for the page.

## Decision Outcome

Chosen: **option 2**. Option 1 changes slides that are published, and a run or a repair could meet half a sentence. Option 3
needs every template twice, and the two would drift.

- **The draft.** `carousel_slide_drafts` holds one row per carousel: per slide the texts and size steps of each language and
  the approval, a `revision`, and `based_on`, a name for the exact slides it started from. Opening the editor writes nothing.
- **Saving** is a compare-and-swap on `revision`. A save that lost, or whose slides were rewritten by a run or a repair,
  answers 409 `slide_draft_changed`; the page offers the newer slides or to put its changes on top of them.
- **Versions.** `carousel_slide_draft_versions` keeps the slides the draft began with, one version per person and five
  minutes, and each finish; the newest 50 stay. Putting one back is an ordinary change, so it can be undone.
- **Undo and redo** live in the page. A reload keeps the saved work, not the steps.
- **The drawing** is the page the exporter opens. Texts are wrapped in private characters before a template draws them and
  become elements with their path afterwards, so no template knows about editing. The page shows it in a sandboxed frame
  without scripts and edits it from outside. A deck without a resized text takes the same code path as before.
- **Sizes** are whole steps from -3 to 8, 8 % each, stored as `text_sizes` with the slide and applied by the renderer. The paper
  template measures its own type and grows a text only as far as it fits. Elsewhere, approving a resized slide runs the layout
  checks of the export and looks for text cut off by its card.
- **The look** (AE-0740) is one record per slide, `look`, kept beside the sizes and carried the same way: background, shade,
  label, and the style of whole texts and of words. It has a version and refuses what it does not know, so a font family, a
  picture frame or more layers can be added. The renderer turns it into rules that name the slide; a slide without a look has
  no new markup and keeps its hash. Words are found by their text and which of several equal ones they are; when they are
  gone, so is their style. A look that changes colours is checked in the exporter's browser: a text needs 4.5:1, or 3:1 when
  large, over what is drawn behind it. Approving refuses a slide where it has less.
- **Approving** a slide runs the validator, the claim rules and the slop gate on it. An approved slide refuses any change until it
  is reopened. On a finished carousel, what already held it before the edit does not hold it again.
- **Finishing** needs every slide approved. Before the final approval it is the approval of the current step with the edited
  slides, queued like any other. On a finished carousel it is the slide edit and the republish; when the files cannot be made,
  the earlier ones stay and finishing can be repeated. Both keep the run guard, the project lock and `lock_version`.
- **While pictures are made and reviewed** the slides can be changed, and keep their pictures (AE-0742, see [ADR-0038](0038-slides-in-one-step.md)).
- **Access** is the access of the carousel, so a company's users reach only its own drafts.

### Consequences

- Good, because a new template or company needs nothing to be editable.
- Good, because the review page and the editor cannot disagree with the files: there is one renderer and one set of rules.
- Neutral, because the drawing follows a save by a moment; the page shows the typed text until it arrives.
- Bad, because approving a resized slide opens a browser on the server and takes a few seconds.
- Bad, because a text without a field of its own, like the opening strip or a quote, cannot be edited yet.

## More Information

- Ticket: AE-0710. Related: [ADR-0025](0025-blog-post-owns-structure-voice-and-images.md),
  [ADR-0032](0032-business-profiles-as-frozen-data.md), [ADR-0034](0034-company-logins-in-the-shared-studio.md).
- Tables are created when the backend starts; an Alembic revision covers databases that migrate.
