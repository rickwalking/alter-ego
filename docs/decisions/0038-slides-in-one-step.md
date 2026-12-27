---
status: proposed
date: 2026-12-27
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0038: Make texts and pictures one step for the person, and two for the workflow

## Context and Problem Statement

The texts, the design and the pictures of a carousel were three waits with a form each, and the slide editor was a page beside
them. A person approved texts without seeing them drawn and saw the slides only at the end. The editor now replaces the forms:
one step, "Slides", that opens with the texts, gets its pictures while the person edits, and ends with one approval.
Does the workflow change with it, and who approves what comes before the pictures?

## Decision Drivers

- Carousels that wait at any phase today go on without a migration.
- The owner's Telegram autopilot and the dashboard autopilot keep their steps and their checks.
- Pictures cost money: they are not made for texts that a check stops.
- A text that a person types while pictures are drawn is never lost.

## Considered Options

1. One new phase in the workflow that writes the texts and draws the pictures.
2. The phases as they are, with the two before the pictures approved by the worker, and one step in the page.
3. The page approves the two phases itself as soon as it sees them waiting.

## Decision Outcome

Chosen: **option 2**. Option 1 needs stored workflows to be converted and both autopilots to be rewritten. Option 3 works only
while a page is open.

- **Starting.** `carousel_picture_starts` holds one row for a carousel whose pictures start by themselves. New carousels get
  one; the owner's autopilot runs and older carousels have none and wait for a person, as before.
- **Deciding** is the pass of ADR-0037 with the same checks, claims and stops. It has two drives: the autopilot approves every
  step before the final review, the slides step only the texts and the design.
- **When a check holds the texts** the editor says which one, and a button starts the pictures. Texts that a person changed
  after a low voice score are judged again first.
- **Editing while pictures are made.** The editor is closed only for a run that may write the texts. A picture belongs to its slide,
  not to a version of its text, so a changed text keeps its picture. An approval of a run does not discard the draft: the
  draft is tied to the slides, and these did not change.
- **One approval.** Approving a slide needs its picture, unless a colour or a gradient takes its place. Finishing approves
  the pictures and brings the edited texts along to the final review.
- **Other versions.** Asking for new texts sends the carousel back to the texts; asking for new pictures leaves the texts.
- **The page.** Links to the earlier steps open this one. The board names the step that a run is making, so a card can show who
  works on it.

### Consequences

- Good, because the person edits what will be published from the first minute.
- Good, because no stored workflow, queue or Telegram message changes.
- Neutral, because the worker takes up to 10 seconds to start the pictures.
- Bad, because pictures are drawn from texts that may still change. A person who changes the subject of a slide asks for new ones.

## More Information

- Ticket: AE-0742. It replaces "While pictures are reviewed" in [ADR-0036](0036-slide-editor-draft.md) and adds a drive to
  [ADR-0037](0037-dashboard-autopilot.md).
- The table is created when the backend starts; an Alembic revision covers databases that migrate.
