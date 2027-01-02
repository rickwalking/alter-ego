---
status: proposed
date: 2026-12-29
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0041: A company made in the studio is stored as its answers

## Context and Problem Statement

A company was a profile file, a starter kit file, its prompts and an entry in `BUSINESS_PROFILE_TENANTS`
([ADR-0033](0033-company-tenants-in-one-dashboard.md)). Each new one needed code and a deploy. The owner wants to invite a
person who then has a studio of their own, and to set what each company may use. How does a company come to exist without
anybody touching the code?

## Decision Drivers

- Creating, changing and pausing a company never needs code, a file or a deploy.
- Whatever the studio learns to do later, every company has it.
- A person answers a few questions, not a profile with forty fields.
- The owner pays for what companies make, so there is a ceiling that holds when requests come at once.
- The listed companies, whose rules are reviewed (insurance), stay as they are.

## Considered Options

1. Store a whole profile per company.
2. Store the answers, and build the profile from them each time it is needed.
3. Keep files, and generate them with a script.

## Decision Outcome

Chosen: **option 2**. A stored profile (1) is a copy that a new field or a better default never reaches. A script (3) still
needs a deploy.

- `studio_companies` holds the key and the answers: name, handle, subject, audience, who speaks and two colors.
  `studio_profile(key, answers)` is the only place that turns them into a profile. It darkens or lightens colors until every
  text on a slide can be read, so any two colors work.
- The prompts are one pack (`studio/v1`, since AE-0807 `studio/v2`, since AE-0831 `studio/v3` for one that speaks as a company) that takes the subject and the audience from the profile. It names no trade.
- Keys are `c-` and 12 random letters and digits. A listed company can never have such a key.
- Carousels keep the profile they were made with, as before, so changed answers count for new ones only.
- Publishing is off for every company.

**The invitation** is a link that lasts 7 days and works once. Its token is shown once and stored as a hash. It follows `#` in
the address, so no server, proxy or log sees it. An answer never tells if a link is old, used or invented. Nothing is sent by
email: there is no sender, and the owner chooses how to send the link.

**The limits** are per day and month in America/Sao_Paulo. A place is taken with one conditional statement, before the work
starts and in its transaction, so requests at the same time cannot pass the ceiling. A row with the key `all` is the ceiling of
every company together. Administrators are not counted.

### Consequences

- Good, because a company exists as soon as the person answers.
- Good, because a change to `studio_profile` or a new prompt pack reaches every company.
- Bad, because that is also a risk: such a change alters what all of them make next. The tests of the pack run over every
  combination of speaker and colors for this reason.
- Bad, because a trade with rules of its own (insurance, health) is not covered by five questions. It still needs a reviewed
  profile in the code.
- Neutral, because pausing refuses the company's people on each request and deletes nothing. The owner can still open it.

### Confirmation

- `backend/tests/features/companies_from_the_studio_ae0801.feature`
- `backend/tests/features/company_limits_ae0802.feature`
- `frontend/tests/features/company-screens-ae0803.feature`
