# AE-0754 — Ask for a new picture for one slide, inside the editor

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Full stack
Owner: Unassigned
Branch: feat/ae-0754-new-picture-in-the-editor
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A person says on the slide which picture they want and in which style, and gets exactly that slide drawn, or reads what was not done.

## Problem

- New pictures are asked for in a form outside the editor, for several slides at once and without a style.
- "The same, only without the coins" draws a wholly different picture: every picture is made from words, the present one is never changed.
- A part of a wish that is not done, such as a real person, is left out without a word.
- When the agent only asks back, the person still loses one of the three rounds of the step.

## Scope

- In the look of a slide: a wish, one of the six styles, and the answer: the new picture to use on this slide, a question, or what went wrong. Nothing changes until the person uses it, so undo and versions work as for any change.
- A wish for a small change changes the present picture and keeps the rest. Only pictures drawn for this carousel are changed, never a photo somebody sent.
- What was not done is always said, also in the round of the pictures on Telegram.
- A question back costs no round, for Davi, Zaya and Tomás. Rounds of the autopilot always count.
- From the test of AE-0752: a sent photo is made smaller first, unused pictures stay out of a new version of the files, a limit on the offset of the picture list, the menu button over the picture window on a phone.

## Non-Goals

- Pictures of real people drawn from words.
- Changing a photo a person sent.
- A new picture on a slide whose template has no place for one.

## Acceptance Criteria

- [ ] WHEN a person asks for a picture on a slide THEN the other slides SHALL stay as they are, and the slide too until the picture is used.
- [ ] WHEN a person chooses any of the six styles THEN the picture SHALL be drawn in it, whatever the carousel's own style is.
- [ ] WHEN the wish is a small change THEN the present picture SHALL be changed; WHEN it was not drawn here THEN the person SHALL be told and nothing drawn.
- [ ] WHEN a part of the wish is not done THEN the answer SHALL say which.
- [ ] WHEN the wish is unclear THEN a question SHALL come back and no picture SHALL be counted.
- [ ] WHEN the server restarts meanwhile THEN the request SHALL end as interrupted within two minutes.
- [ ] WHEN someone else's carousel, too many pictures or a second wish for the same slide is asked THEN it SHALL be refused.
- [ ] WHEN an agent only asks back THEN the round SHALL not be counted.
- [ ] WHEN a version of the files is made THEN it SHALL hold only the chosen pictures its slides show.
- [ ] Seen on the live site.

## Gherkin Scenarios

- `backend/tests/features/asked_pictures_ae0754.feature`
- `frontend/tests/features/asked-pictures-ae0754.feature`

## Notes

- One new table, `carousel_slide_picture_requests`. The backend creates it at start; no deploy one-shot.
- A picture takes about 100 seconds on the image bridge, one at a time.
- A later round of pictures on Telegram draws the slide's own picture. On a slide with a chosen picture that new one is not shown until the choice is taken away.
