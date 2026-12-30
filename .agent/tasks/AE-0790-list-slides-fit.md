# AE-0790 — A list slide fits its page and its points are whole sentences

Status: Dev Complete
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0790-list-slides-fit
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A slide that shows a list has a short lead-in and whole points, all of it inside the page. A text that leaves the page is
found before the files are made.

## Problem

- The main text of a summary or closing slide had no length limit. One came out with 750 characters: its heading left the
  page at the top, the editor said nothing and the files were made.
- The export's layout check looks for a mark the drawn pages never have, so it was skipped in every export. The check that
  does find such a text ran only in the editor, and there only for slides a person had changed.
- Points were made by cutting an outline sentence in half by its number of words.
- The writer had no place for points in its answer, so it wrote them into the main text, and the slide said them twice.
- Taking a repeated heading out of a text left its emphasis marks and the rest of its line behind.

## Scope

- A length limit for the main text of a slide whose contract asks for points.
- The export refuses a slide whose text leaves its place; the approval in the editor measures every slide it approves.
- The writer returns points; points it still writes into the main text are moved to the list.
- An outline sentence is split only at a colon, a dash or a full stop. Otherwise the model writes the point, and without a
  model the whole sentence is the point.
- The points are written, and corrected, in the voice of the persona. The voice score and its limit stay as they are.
- A repeated heading goes with its whole line, and an emphasis around leftovers never stays.

## Non-Goals

- Changing finished files or the texts of finished carousels.
- Reviving the other measures of the skipped layout check.

## Acceptance Criteria

- [x] WHEN a slide's contract asks for points THEN its main text SHALL have a limit the writer, the length fit, the checks
      and the editor share.
- [x] WHEN a text leaves the page on any side THEN the export SHALL refuse the slide by its number.
- [x] WHEN a slide nobody changed does not fit THEN approving it SHALL be refused; a finished carousel's SHALL not.
- [x] WHEN an outline sentence has no title of its own THEN it SHALL never be cut into one.
- [x] WHEN the main text carries the points THEN they SHALL become the list and the lead-in SHALL stay.
- [x] WHEN a repeated heading is taken out THEN no mark or rest of its line SHALL stay.
- [x] WHEN a title or a main text ends on a number THEN it SHALL not be held as cut in half, in either language.
- [x] WHEN a title stops before the word it needs ("Dê atenção à", "Mexer demais pode") THEN it SHALL be held, in either
      language.
- [x] WHEN a persona writes a list slide THEN its points SHALL be asked for in that persona's voice, and WHEN the slide is
      held by its voice score THEN the correction SHALL be asked for the points too, with the same numbers.
- [x] WHEN a list slide's heading or main text says how many points there are THEN it SHALL be the number the slide shows,
      in both languages, and a number about the subject SHALL stay as it is.
- [x] WHEN a closing slide is stored THEN it SHALL have one list of points, under one name, in both languages, and a row
      that already has two English lists SHALL be read, checked and saved as the one that is drawn.
- [x] Seen with the real writer.

## Gherkin Scenarios

- `backend/tests/features/list_slides_fit_ae0790.feature`

## Dependencies

- Blocked by: AE-0781 (stacked on its branch)

## Decision Log

- 2026-12-29: 180 characters for the lead-in. Four full points and 300 characters still fit the page; the limit is about
  a short lead-in, not about the room.
- 2026-12-29: the released contracts stay as they are; a contract may name its own limit, otherwise the default counts.
- 2026-12-29: a point may be a whole sentence without a title, as the editor already allowed. A title alone is no point.
- 2026-12-29: with short lead-ins and whole points, slide 2 of two carousels scored 34 and 35 for its voice. The judge
  reads the points too, but only the main text was rewritten in the persona's voice. The request for points now carries
  the persona's style guide (`carousel_points/v2`), so no extra model call is made.
- 2026-12-29: a title said "estas cinco escolhas" over four actions. The title comes with the outline, before anybody
  knows the number of points, so the number is settled by code in the fresh draft, before the translation, and again in
  the repairs. The check holds what is left. The writer is told to join facts, so a fifth one is not left out.
- 2026-12-29: finished carousels showed empty points that were not empty. The writer now returns a closing slide's points
  as `actions`, so its translation has them too, and the row kept them beside the `features` it draws. The row keeps the
  drawn list only. No check was changed. Rows with both lists are read right as they are; no data change is needed.

## Test Evidence

See `.agent/reports/AE-0790.dev-summary.md`.
