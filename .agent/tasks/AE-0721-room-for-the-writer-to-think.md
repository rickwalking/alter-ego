# AE-0721 — Give the slide writer room to think before it answers

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Backend
Owner: Unassigned
Branch: fix/ae-0721-room-to-think
Created: 2026-12-26
Updated: 2026-12-26

## Goal

A person who asks for other words gets them.

## Problem

On the live site two of three requests ended with "the writer cannot be reached" after 34 seconds. The fast models think before they answer, and their thinking counts toward the limit of 1024 tokens in the prompt file. With nothing left for the words the answer is empty, and the same request is sent again until the time is over. The log did not say why the answer was empty.

## Scope

- A new version of the reword prompt with the limit of the other writing prompts. Its words do not change.
- The reason of an empty answer in the log of the model queue.

## Non-Goals

- The other prompt files with a low limit: their limit is never sent to a model. Only the drafting, the shortening (both 32000) and this prompt send theirs.

## Acceptance Criteria

- [x] WHEN other words are asked THE model SHALL get a limit of 32000 tokens, within the same time limit as before.
- [x] WHEN a model answers without words THE log SHALL have the reason the provider gives.

## Gherkin Scenarios

- `backend/tests/features/room_to_think_ae0721.feature`

## QA Checklist

- [ ] Backend gates
- [ ] After the deploy: ten rewordings on the live site

## Progress Log

- 2026-12-26: found in the live check with real models.
