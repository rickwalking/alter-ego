# Cover prompt prompts v4

Loaded through `agents.prompts.registry` (AE-0691). It follows v2, which is kept for rollback; v3 is
the scene of an automatic cover and is still in use.

- `ideas.yaml` — "Mais ideias": the inputs of v2 plus `call`, the number of the concurrent call.
  Each call writes a few ideas (`count`) of one kind of photo, so calls that do not see each other's
  answers still differ: 1 is outdoors by day, 2 is indoors, 3 is the city at dusk or at night. The
  rules on the topic, the palette and the person, and the shape of the answer, are those of v2.
