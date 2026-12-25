# Cover prompt prompts v5

Loaded through `agents.prompts.registry` (AE-0696). It follows v3, which is kept for rollback; v4 and
v6 belong to "Mais ideias".

- `ideas.yaml` — the scene of an automatic cover: the inputs, the answer and the rules of v3, except
  the clothes. v3 gave examples of garments; v5 gives the only kinds allowed (shirt, t-shirt, polo
  shirt, knit sweater, hoodie or sweatshirt, overshirt, coat, raincoat, jacket that is not black, with
  trousers, jeans or shorts) and names what is not. The server refuses a scene with clothes outside
  the author's usual kinds (`cover_scene_rules.py`) and takes the next one.
