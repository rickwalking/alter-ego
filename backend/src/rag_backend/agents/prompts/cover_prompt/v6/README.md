# Cover prompt prompts v6

Loaded through `agents.prompts.registry` (AE-0696). It follows v4, which is kept for rollback; v3 and
v5 belong to the scene of an automatic cover.

- `ideas.yaml` — "Mais ideias": the inputs, the kinds of photo per call, the answer and the rules of
  v4, plus the kinds of clothes of v5. The server drops an idea with clothes outside the author's
  usual kinds, like any other unusable idea.
