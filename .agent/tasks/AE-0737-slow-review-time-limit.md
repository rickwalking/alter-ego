# AE-0737 — A slow review still ends with scores

Status: Review
Tier: T1
Priority: Medium
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0735-video-findings
Created: 2026-12-27
Updated: 2026-12-27

## Goal

A review does not end without scores only because a model was slow.

## Problem

On the live site a final review ended without scores after 242 seconds. Reviews that read the sources take 117 to 218 seconds, and the limit was 240. One model alone may use 360 seconds before the next one is asked, so the next one never had a turn.

## Scope

- The limit of a review that reads the sources: 420 seconds.

## Non-Goals

- The limit of a review without sources, which stays at 90 seconds.
- The prompts of the review.

## Acceptance Criteria

- [x] WHEN the first model uses all of its time THE review SHALL have time left for the next one.
- [x] WHEN no model answers within the limit THE review SHALL end without scores, as before.

## Gherkin Scenarios

- `backend/tests/features/review_time_limit_ae0737.feature`

## Progress Log

- 2026-12-27: found in a live review; pull request opened together with AE-0735.
