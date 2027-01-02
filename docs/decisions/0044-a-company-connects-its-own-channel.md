---
status: proposed
date: 2027-01-02
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0044: A company publishes on a channel it connected itself

## Context and Problem Statement

The studio serves several companies, and only the owner's carousels could be published. The owner's way out holds one
account for the whole installation: its token comes from the settings or from one row, and every guard on it refuses a
company's carousel. Companies want to publish on their own Instagram. How do they, without one company, or the owner,
ever publishing on the account of another?

## Decision Drivers

- The token of one company is never used for another, nor the owner's for a company, also after a mistake in the code.
- Nobody who runs the studio needs to see a token.
- What is published stays approved by a person, and goes out once.
- The owner's publishing, schedule, Telegram approval, autopilot and statistics stay as they are.
- LinkedIn and Facebook can follow.

## Considered Options

1. Give the owner's publishing a company: a column on its tables, and a token chosen by it.
2. One Meta app of the studio, with a sign-in button for every company.
3. A way of its own: new tables, each company's own Meta app and token, and its own step in the worker.

## Decision Outcome

Chosen: **option 3**.

Option 1 puts the separation into every statement of a path that was written for one account and falls back to the token
of the settings. One forgotten condition publishes on the wrong account. Option 2 needs Meta's review of our app, and makes
one app the single point where all companies stop.

- `modules/company_channels` holds the connection, the publication, the renewal and the pictures. `company_channels` has one
  row for each company and channel, `company_publications` one for each carousel and channel. A new channel is a new value.
- The token lies encrypted with the key that the other credentials use (`CREDENTIALS_ENCRYPTION_KEY`). The company and the
  channel are sealed in with it, so a row copied to another company opens as nothing.
- The company comes from the signed-in person or from the stored carousel, never from the request.
- The provider of tokens reads that one row. It knows neither the settings nor the owner's credential, and without a
  connection it has nothing to give. There is no fallback to turn off.
- `ensure_profile_can_publish`, the guard of the owner's way out, still refuses every company's carousel. The new guard,
  `ensure_carousel_may_go_out`, opens only for a company's own carousel, and says nothing about the channel.
- A company whose profile checks claims or needs an insurer's approval publishes when the
  rules, which are code, find nothing in the saved texts and a person of the company recorded the insurer's approval of
  exactly this content, with a file that proves it (`company_insurer_approvals`). The file lies in that row, so the
  backup of the database has it, and the studio does not check what it says. Both are looked at again right before the post, and a check that
  cannot be done refuses it. A studio that never said whether it sells insurance does not publish (AE-0819).
- Instagram fetches the pictures from an address with a key of 256 random bits, which works for an hour at most and only
  while that approved carousel is being published. Only the hash of the key is stored. The carousel does not become public.
- The worker is a loop in the backend, like the autopilot's. A row is claimed before anything is sent, so two processes
  do not make the same post.

### Consequences

- Good, because the separation rests on two paths that do not meet, not on a condition.
- Good, because a company stops by taking its own token back at Meta, without asking anybody.
- Bad, because each company has to make a Meta app, which is work for somebody who is not technical.
- Bad, because publishing to Instagram now exists twice above the shared Graph client: a change of Meta's may touch both.
- Bad, because a token ends after 60 days if its renewal keeps failing. The company is told ten days before.
- When an answer of Instagram is lost, the studio asks Instagram whether the post is out. If that cannot be told, it does not
  post again, and a person looks at the account.
