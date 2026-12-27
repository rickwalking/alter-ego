# AE-0735 — The slides and the review show what is really there

Status: Review
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0735-video-findings
Created: 2026-12-27
Updated: 2026-12-27

## Goal

Every text of a slide is drawn, and the page shows only problems that are still there.

## Problem

A full live run of a personal carousel, recorded on video, showed:

- A slide with points and no main text was drawn, and exported, with only its title. The project's heading-and-text layout won over the layout that draws points.
- Pictures stayed broken in the editor after they were made. The answer that they were missing was kept by the browser for four hours.
- The notice of a failed run stayed on the page after later runs succeeded.
- The final review of a personal carousel had a quality tab that is always empty.
- A test gave real work one second, and failed on a busy CI machine.

## Scope

- The choice of layout for a slide without a main text.
- Missing pictures in the editor.
- The failed-run notice and the quality tab.
- The time limit in `test_a_slide_fixed_in_time_is_kept`.

## Non-Goals

- The automatic fix of a low voice score in a personal carousel.
- Slides that have a main text: they are drawn as before.

## Acceptance Criteria

- [x] WHEN a slide has points and no main text THE points SHALL be drawn.
- [x] WHEN a slide has a main text THE layout SHALL not change.
- [x] WHEN a picture is not made yet THE editor SHALL leave its place empty, and nothing SHALL keep the answer that it is missing.
- [x] WHEN the carousel moves on after a failed run THE page SHALL show the newest run.
- [x] WHEN a personal carousel has no scores THE final review SHALL have no quality tab.
- [ ] Checked on the live site.

## Gherkin Scenarios

- `backend/tests/features/live_run_findings_ae0735.feature`

## Progress Log

- 2026-12-27: found while recording a live run.
- 2026-12-27: full local run done; pull request opened.
