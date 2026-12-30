# `research_judge/` prompt domain

The researcher decides what a source is worth before anybody writes from it. It names no sector, so every studio
shares it.

## v1

- `fit.yaml`: which sources are about the topic, and what to search for when too few are.
- `wish.yaml`: what a person who read the research wants: other searches, sources out, another summary, or a
  question back when the feedback does not say.

## v2

- `settle.yaml`: the finished research read once more: what every text must respect. New: it never writes that a source
  does not say something, and it is told when the end of the facts was cut off. `fit.yaml` and `wish.yaml` stay in v1.
