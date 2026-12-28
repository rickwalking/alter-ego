# AE-0771 — Loading signs on the studio screens

Status: Dev Complete
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0771-loading-signs-studio
Created: 2026-12-28
Updated: 2026-12-28

## Goal

Every studio screen and button shows that it is working, in the shape of what is coming, without jumps.

## Problem

- Most screens show a lone spinner, a line of text or nothing while they load; some show "nothing here" before the answer.
- Reading a list again takes the content away and puts the spinner back.
- Many buttons only turn grey, and a group of buttons does not tell which one is working.

## Scope

- Shared building blocks: `LoadingRegion`, `RefreshArea`, `SkeletonLine`, `SkeletonRepeat`, `StudioPageLoading`, `LinkPending`.
- Shared hooks: `useLoadState` (first load or refresh), `useSingleFlight` (one press, one request), `usePressed` (which button works).
- All screens of the list below, with `loading.tsx` where a whole page waits.

## Every waiting moment

| Screen | Moment | Before | Now |
|---|---|---|---|
| All pages | opening from the menu or a board card | nothing until the page is there | small sign on the link |
| All pages | page code on its way | nothing | shape of the page (`loading.tsx`), except where the server answers 404 |
| Dashboard | numbers | large spinner | four cards in shape |
| Dashboard | activity and schedule lists | nothing, then a jump | two lists in shape |
| Dashboard, analytics | Instagram numbers | spinner | tiles in shape |
| Analytics | page | spinner | cards and lists in shape |
| Workflow board | board | spinner | columns and cards in shape; filters without counts |
| Workflow board | queue line | nothing, then a jump | chip in shape |
| Workflow board | archive, restore | grey item | spinner in the item until the board is read again |
| Queue | queue | nothing | rows in shape |
| Queue | a failed refresh | old rows, no word | old rows and the error |
| Queue | confirm of a row | grey button | busy button |
| Calendar | first load | spinner | month or week in shape |
| Calendar | another month, reload | spinner in the title | old days stay, "Updating…" |
| Calendar | posts to schedule | spinner | rows in shape |
| Blog list | first load | spinner | cards in shape |
| Blog list | filter, page, reload | spinner in place of the posts | old posts stay, "Updating…"; only the newest answer counts |
| Blog list | hide, delete, create, generate | grey or no sign | busy button, one request |
| Blog editor | post | one grey box | editor in shape |
| Blog editor | versions | text; list lost on reload | rows in shape; list stays |
| Blog editor | save, review, publish, schedule, restore, suggestions | all buttons grey | only the pressed one is busy |
| Blog editor | generation retry | grey button | busy button |
| Personas, rubrics | list | spinner | cards in shape |
| Personas | voice test | text changes | busy button |
| Palettes | list | spinner | cards in shape |
| Palettes | archive | every card busy; a failure was silent | only that card busy; the failure is told |
| Users | list | spinner; toolbar gone | rows in shape; toolbar stays; "Updating…" |
| Users | save in a dialog | grey button | busy button |
| Create (personal) | persona, rubric, theme | select with "none" | place of the select |
| Create (personal) | photos | "No photos yet" | photos in shape; a failed load is told |
| Create (both) | start | free again before the page opened, so a second carousel was possible | busy until the carousel is on the screen |
| Create (company) | profile | text | form in shape |
| Create (both) | autopilot switch | nothing; a failure was silent | place of the switch; the failure is told |
| Carousel workspace | carousel, present step | spinner | steps, card and side column in shape |
| Carousel workspace | generation log | text | rows in shape |
| Carousel workspace | sources | "No sources" | rows in shape; the old ones stay on refresh |
| Carousel workspace | add or read a source | text or no sign | busy button |
| Carousel workspace | approve, ask for a revision, ask for other texts | both grey | only the pressed one is busy |
| Carousel workspace | check a slow run again | no sign | busy button |
| Carousel workspace | draft blog preview | text | busy button; the error is told as one |
| Carousel workspace | save the hook, repair, start over | text or spinner | busy button |
| Carousel workspace | previous, next | no sign | busy button |
| Studio team | team | small spinner | six rows in shape |
| Studio team | autopilot switches | could be pressed again while saving | sign on the switch, closed until the answer |
| Knowledge | page, documents | shape of another layout, no words for screen readers | tabs, search and cards in shape |
| Knowledge | sources of the carousels | text | rows in shape; the page stays while the next loads |
| Knowledge | create, delete a document | no sign; a failure was silent | busy button; the failure is told |
| Knowledge | retry, scope, upload | text changes | busy button |
| Chat | page | shapes, no words for screen readers | same shapes, with words |
| Chat | conversations | empty list | rows in shape |
| Chat | conversations, or their next page, that cannot be read | empty column | the failure is told, with try again |
| Carousel workspace | carousel that cannot be read | "not found" for every failure | "not found" only after a 404; else "could not be loaded", with try again |
| Create (personal) | personas or rubrics that cannot be read | "none" or "default", no word | the failure is told under the select, with try again; starting stays possible |
| Blog editor | versions that cannot be read | "no versions" | the failure is told, with try again |
| Sidebar | companies that cannot be read | "Loading..." next to the error | "Not loaded" |
| Chat | show more | no sign | busy button |

## Non-Goals

- The slide editor, the review page and the publishing parts (AE-0769), pictures and their caching (AE-0770).
- `loading.tsx` at the dashboard, create and blog list levels, and at `create/[id]` and `blog-posts/[id]`: it would send 200 before the server can answer 404.
- `NotificationCenter`: no screen uses it.

## Acceptance Criteria

- [x] WHEN a studio screen loads for the first time THEN it SHALL show the shape of its content, and not a lone spinner or the empty words.
- [x] WHEN content is read again THEN it SHALL stay on the screen with a small sign.
- [x] WHEN a button starts work THEN it SHALL show it at once and SHALL NOT send a second request.
- [x] WHEN the work fails THEN the button SHALL come back and the error SHALL be told.
- [x] WHEN a load fails or finds nothing THEN the screen SHALL look different from loading.
- [x] WHEN a screen reader is used THEN it SHALL hear one sentence and none of the shapes.
- [x] WHEN reduced motion is asked for THEN shapes and spinners SHALL stand still.
- [x] WHEN the server says that a carousel or post does not exist (404) THEN its page SHALL answer 404. Any other answer, or none within 3 seconds, gives a 200 and the page tells the problem itself.
- [x] WHEN a carousel cannot be read for another reason than a 404 THEN the page SHALL say that it could not be loaded and offer to try again.
- [x] WHEN the conversations, the personas, the rubrics or the post versions cannot be read THEN the screen SHALL say so in their place and offer to try again.

## Gherkin Scenarios

- `frontend/tests/features/loading-signs-studio-ae0771.feature`

## Decision Log

- 2026-12-28: the background reads of the board, the queue and the log get no sign: they run every few seconds and a sign would flicker.
- 2026-12-28: in the queue all buttons of a row look busy together, since the state is kept for each row.
- 2026-12-28: the spinner in a button is hidden from screen readers; its English "Loading" was part of every button name.

- 2026-12-28: the shapes use `bg-text-muted/25`; the first shade was nearly invisible on the dark cards.
- 2026-12-28: a real server gave 200 for an unknown carousel and 404 for an unknown post. This could not be repeated: with a stand-in backend that says 404, both answer 404 (built app and development server, with and without served companies, answers after 0 to 1200 ms, four kinds of client). What the code shows: `create/[id]/layout.tsx` calls `notFound()` only when the backend's answer to `GET /api/carousels/{id}` is a 404. After a 401, 422, 500 or more than 3 seconds it lets the page load, with status 200. The words of the not-found view are part of the HTML of every create page, also when it is not shown, so finding them in the HTML proves nothing. Next check: the status and the time of that backend request for the same session.

## Progress Log

- 2026-12-28: built and tested.
- 2026-12-28: fixed the points of the check on a real backend.

## Files Touched

- `frontend/src/components/` (skeleton, spinner, button, switch, loading blocks, stat card, activity list, sidebar)
- `frontend/src/lib/` (use-load-state, use-single-flight, use-pressed, use-resource-collection)
- `frontend/src/app/dashboard/**`, `frontend/src/app/(admin)/admin/users/`
- `frontend/src/modules/` (editorial, editorial-operations, knowledge, palette, persona, publishing/blog, studio-team)
- `frontend/src/i18n/locales/` (new `studioLoading` texts in both languages)

## Test Evidence

See `.agent/reports/AE-0771.dev-summary.md`.
