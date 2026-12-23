# AE-0682 — Let a person get a slide past the voice check

Status: Intake
Tier: T2
Priority: High
Type: Bugfix
Area: Cross-cutting
Owner: Unassigned
Agent Lane: architect → developer → qa → release
Parent: AE-0645
Created: 2026-12-23
Updated: 2026-12-23

## Goal

A slide that a person rewrote by hand can be approved on a company's carousel.

## Problem

At the content step the edits are saved with the approval, and a voice score under 70 disables the approval. When the
automatic fix does not reach 70 the person can only ask for a revision of the step. In the tenth real run three slides
stayed under 70 after three fixes. The judge also gave one unchanged closing slide 58, 62 and 50.

## Acceptance Criteria

- [ ] WHEN a person changes the text of a held slide THE voice score of the old text SHALL NOT stop the approval.
- [ ] WHEN that text breaks a claim, wording or format rule THE approval SHALL still be refused.
- [ ] WHEN a slide was not changed by a person THE voice check SHALL hold as before.
- [ ] WHEN a personal carousel is approved THE behavior SHALL be the same as before.

## Non-Goals

- Lowering the minimum voice score.

## Decision Log

- Needs the owner's decision first: it lets text no judge scored through, on a person's responsibility.

## Progress Log

- 2026-12-23: found while rehearsing the beta presentation.
- 2026-12-23: seen again in the eleventh real run. One slide stayed at 68 of 70 after three presses of the fix and
  blocked the carousel. The opening slide passed (62 to 72) with flatter text than the one that was held.
