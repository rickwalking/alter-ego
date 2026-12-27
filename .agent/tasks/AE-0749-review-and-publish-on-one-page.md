# AE-0749 — Review and publish on one page

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0749-review-publish-page
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person reviews, approves and publishes a carousel on one page, with the slides large and the texts below.

## Problem

- The final review and the publish page show the same carousel twice, with the same texts in two editors.
- The slide text fields of the publish page repeat what the slide editor does better.
- The slides are small and the page is long.

## Scope

- Step 5 becomes "Revisar e publicar" and is the last one. The publish page's address and `?step=publish` open it.
- Slides: thumbnails, one large slide, PT/EN, "Abrir no editor".
- Side column before the approval: what the reviewer found with a link to each slide, the scores, "Pedir mudanças" and "Aprovar carrossel".
- Side column after the approval: Instagram (now, scheduled), LinkedIn, site and blog, files.
- Texts: caption, LinkedIn and blog, read only until "Editar", with limits, copy and earlier versions.
- One page for every company: what shows follows the company's settings.

## Non-Goals

- Posting to LinkedIn directly. New pictures inside the editor. Editing an approved carousel without reopening it.

## Acceptance Criteria

- [ ] WHEN a carousel reaches the final review THEN step 5 SHALL show its slides, what to look at, the texts and the decisions on one page.
- [ ] WHEN it is approved THEN the same page SHALL offer the channels and files the company may use, and nothing SHALL be published by the approval.
- [ ] WHEN an old publish address is opened THEN the new page SHALL open.
- [ ] WHEN a text has unsaved edits THEN approving, asking for changes, publishing, copying and the blog post SHALL wait, and leaving SHALL ask first.
- [ ] WHEN a company's score is below the minimum THEN the page SHALL say so on top and under the approve button, and approving SHALL score the new texts again.
- [ ] WHEN publication is off THEN the page SHALL say so and offer the files.
- [ ] WHEN the run failed, still works or the files are not ready THEN the page SHALL say it in place of the actions.
- [ ] The page SHALL work at 390 px and 1440 px in both themes.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `frontend/tests/features/review-publish-page-ae0749.feature`

## Notes

- The drawing closes the approve button while a score is too low. It stays open: only an approval scores the texts again, so a closed button could never open.
- "Publicar agora" on Instagram shows after the approval only. The Telegram button still approves and publishes in one tap.
- The step to send a request back to stays next to "Pedir mudanças".
- The slide text fields and the side by side text list are gone; the slide editor does both.
