# AE-0819 — Check claims and the insurer's approval right before publishing

Status: In Development
Tier: T2
Priority: Medium
Type: Feature
Area: Backend, Frontend
Owner: Unassigned
Branch: feat/ae-0819-insurance-publishing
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
- The question about insurance when a studio is set up, and the facts it needs.
- A question before a carousel becomes public on the company's account.

## Non-Goals

- Changes to the rules themselves.
- Publishing of the personal studio.

## Acceptance Criteria

- [x] WHEN a saved text breaks a claim rule THEN the carousel SHALL NOT be published, and the page SHALL say where.
- [x] WHEN the content changed after the insurer's approval THEN the carousel SHALL NOT be published until it is approved again.
- [x] WHEN the check cannot be done THEN nothing SHALL be published.
- [x] WHEN a post is planned or automatic THEN the same checks SHALL run at the moment it goes out.
- [x] WHEN both hold THEN a company with claim rules SHALL publish like the others.
- [x] WHEN a picture or the cover changed after the approval THEN another approval SHALL be needed.
- [x] WHEN an approval is recorded THEN a file that proves it SHALL be attached, a PDF, PNG or JPEG of at most 5 MB, known by its content.
- [x] WHEN the proof cannot be read THEN the approval SHALL NOT count, and nothing SHALL be published.
- [x] WHEN a proof is opened THEN only people who may see that company's carousel SHALL get it, as a download.
- [x] WHEN a fact of an insurance company is missing THEN it SHALL be refused, and the page SHALL name the fact.
- [x] WHEN a studio is set up THEN it SHALL be asked whether it sells or advertises insurance, and a yes SHALL give it the insurance rules.
- [x] WHEN a no does not fit the description or a carousel THEN the question SHALL be asked again.
- [x] WHEN a studio never answered THEN it SHALL NOT publish.
- [x] WHEN a person publishes now, tries again, or turns automatic publishing on THEN the page SHALL ask first.

## Gherkin Scenarios

- `backend/tests/features/insurance_publishing_ae0819.feature`
- `frontend/tests/features/insurance-publishing-ae0819.feature`

## Implementation Plan

- `modules/company_channels/readiness.py` looks at the content when a person asks, when the worker starts a post and right before the last call. The check of the claims and the approval is part of it (`insured.py`).
- The studio's answer becomes the profile (`studio_companies/domain/profile.py`).

## Decision Log

- 2027-01-02: split from AE-0818. Until this is done, companies with claim rules may connect and not publish.
- 2027-01-02: `review_hash` of the starter kit covers the standard texts of a listed company, in both languages, and no carousel. It stays as one of the facts such a company needs; the approval of a carousel is a new table.
- 2027-01-02: one approval covers the drawn slides and their texts in both languages, the caption and the facts of the company. It does not cover the LinkedIn texts, the blog post and the PDF, which do not go out here. The claim rules do read the LinkedIn texts.
- 2027-01-02: a person of the company records the approval and names who gave it. The studio cannot verify it.
- 2027-01-02: the word of the company is not enough. Recording an approval needs the insurer's answer as a file. Nobody at the studio checks what it says, and the page says so.
- 2027-01-02: the file is kept in the database, in the row of its approval. The database outlives a deploy and is what the documented daily backup copies. The folder of the carousels would also outlive a deploy, but not every backup instruction has it, and a file there can be lost apart from its row.
- 2027-01-02: at most 10 approvals for one carousel, those taken back included, so the files cannot grow without end.
- 2027-01-02: the Susep number stays off the slides for now.
- 2027-01-02: an automatic post waits for the approval; recording it then publishes, and the page says so before.
- 2027-01-02: the label and the signature a person puts on a slide were not read by the claim rules. Now they are, in the final review too.
- 2027-01-02: an insurance studio keeps the texts of the prompts for studios and gets the rules, sources, banned phrases and footer of the shipped insurance profile.

## Open Questions

- Does the insurer want the Susep number of the company on the slides? To be asked. Until then no slide shows it.

## Progress Log

- 2027-01-02: written.
- 2027-01-02: built.
- 2027-01-02: proof of the approval added.

## Files Touched

- `backend/src/rag_backend/modules/{company_channels,business_profile,studio_companies}`, `claims_gate.py`, `slide_look.py`, one migration
- `frontend/src/modules/{publishing/company-instagram,studio-companies}`, the review page, the texts

## Test Evidence

- `.agent/reports/AE-0819.dev-summary.md`
