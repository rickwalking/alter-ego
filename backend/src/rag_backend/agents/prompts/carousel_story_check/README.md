# `carousel_story_check/` prompt domain

Reads written texts next to everything the author told and the research found, and rewrites only the sentences that tell
an experience or a fact nobody gave. The code keeps every other text as it was. It names no sector, so every prompt pack
shares it.

## v1

- `check.yaml`: the texts, what the author told, what was asked and the facts, each as delimited data.

## v2

- `check.yaml`: as v1, and no correction says that a source does not say something. When the end of the facts was cut off
  the reader is told, and a number or a law it does not find there stays.

## v3

- `check.yaml`: as v2, with the texts of the sources next to the facts that sum them up. Each one is data of its own, under
  its number and its site. A correction wins over a page, and what a page tells in the first person is not the author's.
