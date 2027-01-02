# AE-0819 — Check claims and the insurer's approval right before publishing

Status: Intake
Tier: T2
Priority: Medium
Type: Feature
Area: Backend
Owner: Unassigned
Branch: TBD
Created: 2027-01-02
Updated: 2027-01-02

## Goal

A company whose claims are checked, or whose texts an insurer approves, can publish on its own Instagram, and only texts that passed both go out.

## Problem

AE-0818 lets a company connect its account. A company with claim rules is refused when it publishes, because the rules are checked while the texts are written and not on the saved texts right before they go out. A person may change a slide or the caption in between, and the insurer's approval does not say which texts it was given for.

## Scope

- The claim rules on the saved slides and the caption, right before the post is made.
- The insurer's approval tied to the exact content: another content needs another approval.
- The refusal in plain words, with the place in the text.
- Then, and only then, the door for these companies in `ensure_company_may_publish`.

## Non-Goals

- Changes to the rules themselves.
- Publishing of the personal studio.

## Acceptance Criteria

- [ ] WHEN a saved text breaks a claim rule THEN the carousel SHALL NOT be published, and the page SHALL say where.
- [ ] WHEN the content changed after the insurer's approval THEN the carousel SHALL NOT be published until it is approved again.
- [ ] WHEN the check cannot be done THEN nothing SHALL be published.
- [ ] WHEN a post is planned or automatic THEN the same checks SHALL run at the moment it goes out.
- [ ] WHEN both hold THEN a company with claim rules SHALL publish like the others.

## Gherkin Scenarios

- To be written first, as `backend/tests/features/publication_recheck_ae0819.feature`.

## Implementation Plan

- To be planned. The place for the check is `modules/company_channels/readiness.py`, which already looks at a fingerprint of the content right before the post.

## Decision Log

- 2027-01-02: split from AE-0818. Until this is done, companies with claim rules may connect and not publish.

## Progress Log

- 2027-01-02: written, not started.

## Files Touched

- None yet.

## Test Evidence

- None yet.
