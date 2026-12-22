---
status: proposed
date: 2026-12-22
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0032: Business profiles as versioned data, frozen on each carousel

## Context and Problem Statement

The carousel pipeline serves one brand. Its identity is spread over constants and prompts: the CTA
sentence and website (`carousel_cta.py`, `strategies/cta.py`, `strategies/cta_follow.py`), the persona
looked up by the name "Pedro", tech-only prompts, and themes and image styles written for technology.
A life-insurance project rendered today, with its own creator name and handle, still prints
`marinssolutions.com` and "eu traduzo IA em decisões reais"
([evidence](../design/business-profiles/baseline/seguros-renderer-atual.webp)).

How do we serve a second business without changing what the first one produces?

## Decision Drivers

- The personal profile's output must not change.
- Each company's data, accounts and credentials stay separate (owner decision, 2026-12-22).
- A carousel in progress must not change meaning when a profile is edited.
- A second sector must need data, not a fork or a copied workflow.
- The beta is a presentation, so it should add little that a later version would have to undo.
- Prod gets new columns through a deploy one-shot, not Alembic.

## Considered Options

1. Environment variables per deployment.
2. A fork or a copied workflow per business.
3. Database tables with revisions, activation and an admin API from the start.
4. Versioned YAML profiles in the repository, with a snapshot stored on each carousel.

## Decision Outcome

Chosen: **option 4**, with one deployment per business from the beta on. Option 3 can later replace the storage behind the same port.

- A typed `BusinessProfile` (`extra="forbid"`, no secrets) is loaded from YAML through a
  `BusinessProfileRepository` port. Two ship: `pedro` and `seguros-de-vida`.
- `BUSINESS_PROFILE_KEY` sets the one profile a deployment serves. Unset means `pedro`, so the current
  server needs no change. An unknown key stops startup. Clients cannot choose a profile.
- `carousel_projects` gains `business_profile_key` and `business_profile_snapshot`. A NULL key means
  `pedro`, so no existing row is rewritten. The snapshot is written once, at creation, and every later
  step reads it.
- Profiles choose among things that exist in code: content modes, a prompt pack, a visual template and
  gates. A profile cannot contain a template, a prompt or CSS.
- A value missing from a profile renders nothing or blocks. It never falls back to another profile.
- `pedro` selects `legacy` prompts and `neon_shell`: the current code path, guarded by golden tests.
- The insurance deployment has its own database, index, media, queue, cache, domain, users and secrets. It is
  deployed by hand from a chosen release. It refuses to start with a personal channel credential.
- Publication stays off for insurance until the company approves the wording and supplies its registration.

### Consequences

- Good, because a new sector is a YAML file, a persona and, if wanted, a new template.
- Good, because the snapshot gives resume safety without revision tables.
- Bad, because editing a profile needs a pull request until the admin ticket ships.
- Good, because no query, cache or job needs a tenant filter.
- Bad, because each client adds a server, its cost and its upgrades.
- Bad, because two visual templates have to be maintained.

## More Information

- Plan: [business-profile-generalization.md](../plans/business-profile-generalization.md)
- Design: [business-profiles](../design/business-profiles/README.md)
- Builds on [ADR-0019](0019-palettes-as-data.md) (snapshot at generation) and
  [ADR-0021](0021-content-mode-pov.md) (roles on top of slide types).
