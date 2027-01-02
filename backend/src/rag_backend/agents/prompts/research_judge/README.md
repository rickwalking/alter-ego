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

## v3

- `settle.yaml`: as v2, with the texts of the sources next to the facts that sum them up. Each one is data of its own, under
  its number and its site. A correction wins over a page, and what a page tells in the first person is not the author's.

## v4

- `fit.yaml` and `wish.yaml`: as v1, for a carousel of a company. They name the country and the language of its readers: a
  page about the rules, prices or products of another country does not count, and the searches are in that language. The
  personal studio stays on v1. `settle.yaml` stays in v3.

## v5

- `fit.yaml`: as v4, for a carousel a company signs as a company. It also says who publishes each source: whoever makes the
  rule or the count, a neutral reporter, or somebody the reader could buy from instead. It knows what the company does from
  its profile and names no sector. The first search looks for the law or the public body that decides the topic. `wish.yaml`
  stays in v4, and a studio that speaks as a person stays on v4 or v1.
