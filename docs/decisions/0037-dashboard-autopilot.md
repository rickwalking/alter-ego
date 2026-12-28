---
status: proposed
date: 2026-12-26
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0037: Let the studio's autopilot approve the steps before the final review

## Context and Problem Statement

Every step of a carousel ends with an approval by a person. The owner's Telegram autopilot already passes steps whose checks
are fine, but only for its own runs. Every studio now gets a switch per carousel. Who decides a waiting step, with which rules,
and how is it certain that nothing is finished or published without a person?

## Decision Drivers

- One set of checks: the autopilot must not have rules of its own that drift from the existing ones.
- An approval by the autopilot takes the same path as one by a person, with the same guards, line and daily limit.
- The final review and publishing always belong to a person.
- A restarted worker neither repeats a step nor forgets a carousel.
- The owner's Telegram autopilot does not change.

## Considered Options

1. Make a Telegram autopilot run for every carousel whose switch is on.
2. Approve inside the workflow, by skipping the pause of a step.
3. A pass of the generation worker that looks for waiting steps and approves them as a reviewer.

## Decision Outcome

Chosen: **option 3**. Option 1 brings Telegram messages, covers and scheduled publishing that a studio does not want. Option 2
hides the pause from the queue, the limits and the audit log, and cannot be switched off while a run is going.

- **Storage.** `carousel_autopilot` holds the switch, who set it, why it stopped and the last step it approved.
  `studio_autopilot_defaults` holds the choice of each studio for new carousels. Without a row it is off.
- **Deciding.** Every 10 seconds the worker reads the carousels that are switched on and wait. So a carousel that waited
  before the switch was turned on, or while the worker was down, is found like any other.
- **The checks** are those of the owner's autopilot (`autopilot.step_check`): sources, slides, voice score, blocked phrases,
  quality findings, design and pictures. On top, whatever would make the engine refuse an approval holds every step.
- **Approving.** Under the project's lock and the lock on the switch, the step is claimed with its `lock_version` and the run is put in
  the line, in one transaction. The reviewer is `dashboard-autopilot`, so the log shows who approved.
- **Stopping.** A stop belongs to a step at one `lock_version`. Nothing is tried again until a person acts, which raises the
  version. A step that comes back without that after an approval is a stop too.
- **Edits.** A step whose slides have changes in the editor that were not applied waits, because approving it would leave them
  behind. This stop is looked at again on every pass, so applying or undoing the changes is enough. Archived carousels are skipped.
- **The final review** is refused in two places: the module approves only the steps before it, and the queue refuses a
  final review whose reviewer is the autopilot. Nothing in the module can publish.
- **The owner's runs.** A carousel with a run of the Telegram autopilot, finished or not, has no switch and is never picked up.
- **The page** reads the state every few seconds while the autopilot is on. The answer names the step it was read at, so a page that
  missed a live event reads the workflow again.

### Consequences

- Good, because a new company gets the switch without any code or data of its own.
- Good, because a change to a check applies to people, to Telegram and to the dashboard at once.
- Neutral, because a step waits up to 10 seconds before it is approved.
- Good, because a text that a person wrote by hand does not stop the autopilot for its voice score (changed on 2026-12-28; it did before). The score of every other text still counts.

## More Information

- Ticket: AE-0708. Related: [ADR-0020](0020-grokbot-autopilot.md), [ADR-0032](0032-business-profiles-as-frozen-data.md),
  [ADR-0034](0034-company-logins-in-the-shared-studio.md).
- The same pass starts the pictures of a new carousel when the switch is off: [ADR-0038](0038-slides-in-one-step.md).
- Tables are created when the backend starts; an Alembic revision covers databases that migrate.
