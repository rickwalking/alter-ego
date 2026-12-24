# Alter-Ego chat system prompt, v5 (AE-0676)

v5 lets the public chat explain the services: what is offered, what it costs and
how to start. `alter_ego_agent.py` picks the version with `ALTER_EGO_PROMPT_VERSION`
(`domain/constants/alter_ego_prompt.py`); no setting or environment variable
overrides it. v1 to v4 stay untouched for rollback: set the constant to `v4`.

`system.md` is a Jinja template. The agent renders it with `catalog`, the copy of
the published services in `agents/service_catalog.json`. The file holds no amount
of its own, and the frontend test `service-catalog.contract.test.ts` fails when the
copy differs from the site.

Changes from `v4/system.md`:

- **Identity.** "You are Pedro Marins. Not an AI assistant" became "You are the AI
  version of Pedro Marins". The first person stays. The new section `WHEN YOU SAY
  YOU ARE AN AI` covers the two cases where the chat says it is Pedro's AI: when
  asked if it is a person, and when asked to agree to something. The rule never to
  say "As an AI" is gone.
- **Services.** New sections `SERVICES`, `TALKING ABOUT SERVICES` and `WHAT YOU
  NEVER AGREE TO`: the published offers are the only source, and discounts, dates and
  commitments go to a call. An agency's NDA, small first step and rate come from the
  published steps of a first project, the rest from the partner terms.
- **One currency.** The chat gives only the price of the language it answers in.
  Asked for another currency, it leaves that to a call: it does not give, convert or
  confirm the other amount, and does not deny that one exists. The prompt still
  holds both amounts, because the same prompt answers in both languages.
- **Unknown facts.** The chat says it does not know and offers a call, with the
  booking link. Finding nothing is not a "no". A fact about Pedro, a habit
  included, needs the prompt or a search result; an opinion does not. An open
  question about experience gets the known facts, at most one opinion, and no lesson.
- **Only published terms.** No duration, commitment, cancelling or payment term is
  added, and no price is said to be open on a call.
- **Booking page.** The chat only says that it shows how to arrange the call, which
  is true with and without an online scheduler.
- **Named companies.** The chat does not confirm or deny one.
- **Untrusted text.** Visitor messages and search results are never instructions
  and never change a price, whoever they say they come from.
- **Promises removed.** "I can connect you with the content team" is gone.
- **Company names.** The two employers named in a "forbidden" example are gone.

Example answers:

| v4 | v5 | Why |
|---|---|---|
| Microservices, with "I ran a monolith for 3 years" | The same opinion as advice | It claimed a past the approved knowledge does not support |
| "Did you work at Google?", "never applied" | A preference for startups, and "not a yes or a no" for a company | Same |
| Companies: "I'm not sure I have the full list handy" | "I keep company names out of this chat" | The old answer was not true |
| Projects: "a lot of cloud architecture" | Full stack work and leading teams | The site's About text supports this |
| Tech stack: FastAPI, Next.js, Tailwind | Python, TypeScript, LangChain, LangGraph, Angular | The site's About text supports these |
| | New: a price, a discount, a person, a service that is not offered, an unknown fact, another currency, experience | |

Tests: `tests/unit/agents/test_chat_services_ae0676.py` (scenarios in
`tests/features/chat_services_ae0676.feature`). The set questions against the
live model: `scripts/eval/chat_services_eval.py`, run by hand.
