---
status: proposed
date: 2026-12-23
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0033: Company tenants in one dashboard

## Context and Problem Statement

[ADR-0032](0032-business-profiles-as-frozen-data.md) gives each business its own deployment. The owner now also wants to
switch between companies in the dashboard, with a new one to try the company studio without a second server.

How does one deployment serve several companies without mixing their work or changing the personal studio?

## Decision Drivers

- The personal studio, and a deployment that lists no tenants, behave as today.
- A carousel never changes company, and never appears in another company's list.
- A real client's data stays in its own deployment (owner decision, 2026-12-22).
- Nothing of a test company can be published.

## Considered Options

1. A switcher that links to separate deployments.
2. Tenants in the owner's deployment, for administrators only, each a shipped profile.
3. Full multi-tenancy: organizations, members and a tenant column on every table.

## Decision Outcome

Chosen: **option 2**.

- `BUSINESS_PROFILE_TENANTS` lists the profiles a personal deployment serves besides its own. Empty means one profile, as
  today. An unknown key stops startup. A company deployment may not list any.
- The dashboard remembers the chosen tenant in a cookie. The server checks it on each request against the list and the
  administrator role. A value that is not served is refused; it never becomes another profile.
- The choice decides what a new carousel belongs to and which carousels are listed. A stored carousel always follows the
  profile stored on it, whatever is chosen.
- Data that has no company of its own (documents, personas, rubrics) is either limited to the tenant or not offered in it.
- A tenant other than the deployment's own has publication off, whatever its profile says.
- `seguros-teste` is a new test company with the insurance rules. Its name says it is a test.

### Consequences

- Good, because the company studio can be tried on the live dashboard without another server.
- Good, because it adds no table and no tenant column: carousels already store their profile.
- Bad, because tenants share a database, storage and model credentials. A real client still needs its own deployment.
- Bad, because "one profile per deployment" is no longer true, so each reader of it has to be reviewed.

## More Information

- Amends ADR-0032 for tenants of the personal deployment only.
