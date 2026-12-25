---
status: proposed
date: 2026-12-24
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0034: Company logins in the shared studio

## Context and Problem Statement

[ADR-0033](0033-company-tenants-in-one-dashboard.md) lets an administrator switch between companies, and sends a real
client to its own deployment. The owner now wants one studio that several companies sign in to, each person seeing only
their company.

How does a user belong to a company, and how is it certain that they reach nothing else?

## Decision Drivers

- A mistake in one route must not open another company's work.
- A route added later must be closed to company users until someone opens it.
- The owner's users and sessions keep working as they are.
- Production adds tables at startup, but no columns.

## Considered Options

1. A deployment per company, as before.
2. A user belongs to at most one company, and one gate binds every request of theirs to it.
3. Full multi-tenancy: memberships, per-company roles and a company column on every table.

## Decision Outcome

Chosen: **option 2**.

- `user_companies` holds the company of a user. It is set when the user is created and never changes. No row means one
  of the owner's users.
- The access token names the company. A token whose company is not the stored one is refused like an expired one.
- `bind_company` runs before every route. For a company's user it binds their company, ignores the switcher's cookie,
  and refuses every path that is not in `MEMBER_PATHS`. A carousel named in the path must be the company's, or the
  answer is 404.
- Users of one company share its carousels. Only the creator deletes one for good.
- A company's user is never an administrator.
- The studio may have an address of its own (`STUDIO_HOST`). It shows nothing of the owner's site and takes only
  companies' users. It is presentation: access never depends on the address.
- When the company is no longer in `BUSINESS_PROFILE_TENANTS`, its users are refused. They never fall back to the
  owner's studio.

### Consequences

- Good, because isolation does not depend on each route remembering it.
- Good, because a new route is closed to companies by default.
- Bad, because older code ignores the company of a user, so a rollback needs their users deactivated first.
- Bad, because companies share a database, storage and model credentials.
- Bad, because a person who works for two companies needs two users.

## More Information

- Replaces two parts of ADR-0033: "for administrators only", and that a real client needs its own deployment. A
  separate deployment stays possible.
- Publication stays off for every listed company.
