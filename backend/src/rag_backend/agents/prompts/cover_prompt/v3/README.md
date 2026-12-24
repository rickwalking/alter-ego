# Cover prompt prompts v3

Loaded through `agents.prompts.registry` (AE-0689). "Mais ideias" on the website does not use it.

- `ideas.yaml` — the scene of an automatic cover. The inputs of v2 plus `latest`, the clothes, pose
  and place of the owner's latest covers (sanitised, delimited as data; left out when there are
  none), which every idea must avoid. It is rendered for two
  ideas, because one is used and six took the fast model about a minute. It asks for fewer jackets and no black one, for clothes that
  suit the place, and for every short field to be filled in. The answer has the shape of v2; the
  server takes the first idea that names every choice, repeats no recent clothes, pose or place and
  says nothing about the person (names, age, body, hair, skin, ethnicity).
