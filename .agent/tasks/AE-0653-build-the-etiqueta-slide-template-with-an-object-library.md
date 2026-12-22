# AE-0653 — Build the Etiqueta slide template with an object library

Status: In Development
Tier: T2
Priority: High
Type: Feature
Area: Backend
Owner: Claude
Agent Lane: planner → architect → developer → qa → release
Branch: feat/ae-0653-etiqueta-template
Kanban Card: TBD
Parent: AE-0645
Phase: Beta
Plan Item: GEN-05
Created: 2026-12-22
Updated: 2026-12-22

## Goal

The official renderer produces decks that match the approved insurance reference.

## Problem

Neon Shell is the only template. Light palettes recolor it but keep its card grids, gradient button and radial glow.

## Scope

- Visual templates become selectable by profile. Neon Shell is the first one, unchanged.
- `etiqueta`: ground colors, label component, compositions for each educational role, footer citation, CTA with the profile mark.
- An SVG library of about 12 objects (lunchbox, mugs, folder, envelope, torn label, sheet, keys, notebook, drawer, phone, calendar page, coat hook) with label slots.
- Self-hosted Gabarito and Gochi Hand, both open licensed. Export waits for them.
- A fixed fallback object per role when the model picks an unknown key.
- The business outline returns an object key and label text for each slide, not an image prompt (moved from AE-0652).

## Non-Goals

- AI-generated images in this template.
- Restyling Neon Shell.
- User-editable templates.

## Acceptance Criteria

- [ ] WHEN the reference copy is rendered THE 8 slides SHALL match `docs/design/business-profiles/slides/` in composition, approved by the owner side by side.
- [ ] WHEN a slide is exported THE size SHALL be 1080 x 1350 (2160 x 2700 in HD) with copy clear of the footer.
- [ ] WHEN label text is at its maximum length, with accents, THE text SHALL stay inside the label.
- [ ] WHEN a font fails to load THE export SHALL fail with a typed error, not use a fallback.
- [ ] WHEN text sits on any ground THE contrast SHALL be at least 4.5:1, or 3:1 for headings.
- [ ] WHEN a `pedro` deck is rendered THE HTML SHALL equal the baseline golden.

## Gherkin Scenarios

```gherkin
Feature: Etiqueta template
  Scenario: Render the reference deck
    Given the approved insurance copy
    When the official renderer exports it in PT and EN
    Then every slide is 1080 by 1350 with its object, copy and citation

  Scenario: Long name on a label
    Given a label text of the maximum length
    When the slide is rendered
    Then the text fits inside the label border

  Scenario: Unknown object
    Given a slide whose object key is not in the library
    When it is rendered
    Then the role's fallback object is used and a warning is recorded
```

## Affected Areas

- Backend, Tests, Docs

## Dependencies

- Blocks: AE-0654, AE-0657
- Blocked by: AE-0649, AE-0651
- Related: [plan](../../docs/plans/business-profile-generalization.md), [ADR-0032](../../docs/decisions/0032-business-profiles-as-frozen-data.md), [design reference](../../docs/design/business-profiles/README.md)

## Implementation Plan

1. Template port, with Neon Shell behind it.
2. Label and object library from the reference deck.
3. Role compositions, fonts, export checks.

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Personal profile goldens pass
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-22

Ticket created from the generalization plan, narrowed for the presentation beta.

Template, object library, export checks and the outline's object choice built. The export
tests run in a real browser, so the backend test job now installs it.

## Files Touched

- `backend/src/rag_backend/application/services/carousel_template/etiqueta/` (template, objects, fonts)
- `backend/src/rag_backend/domain/slide_objects.py`, `domain/constants/visual_templates.py`
- `backend/src/rag_backend/infrastructure/external/playwright_etiqueta.py`
- `backend/src/rag_backend/agents/prompts/business/v1/outline.yaml`
- `backend/Dockerfile`, `frontend/public/seguros-de-vida-mark.svg`

## Test Evidence

Pending.

## QA Report

Pending.

## Decision Log

- A profile that selects `etiqueta` must state every color it draws with; a missing one is refused at validation.
- The last slide's heading is the profile's CTA sentence, as in Neon Shell, not the reference's shorter line.
- Gochi Hand has a reserved font name, so both fonts ship unmodified, with their licenses.
- Each object has its own label limit (8 to 18 characters). A longer text leaves the label blank.
- News carousels on this template also use the library, so no image is generated for them.

## Blockers

None.

## Final Summary

Pending.
