# Alter-Ego chat system prompt, v6 (AE-0686)

v6 lets the public chat show the open times for a call. `alter_ego_agent.py` picks
the version with `ALTER_EGO_PROMPT_VERSION` (`domain/constants/alter_ego_prompt.py`).
v1 to v5 stay untouched for rollback: set the constant to `v5`. The model keeps the
tool then, with only the tool's own description as a rule.

`system.md` is a Jinja template. Next to `catalog` (see `../v5/README.md`) it gets
`call_times`: true when the chat can look up open times, which needs a configured
Cal.com event, the personal deployment and the live chat of a visitor without an
account.

Changes from `v5/system.md`:

- **New section `CALLS AND TIMES`.** In both cases the chat never writes a day or a
  time, never says that a call is booked and never asks for personal data.
- **With times.** The chat uses `show_call_times` and says that the times are below
  and that the call is booked on Cal.com. The tool tells the model only that the
  times are shown: the times go to the visitor as data, not through the model.
- **Without times**, or when the lookup finds none: a link to the booking page, as in v5.
- **Cal.com** may be named when times are shown. v5 never named a scheduling tool.
- **Examples.** Two about a call with times, one without.

Tests: `tests/unit/agents/test_chat_call_times_ae0686.py`. The set questions against
the live model: `scripts/eval/chat_services_eval.py`, run by hand.
