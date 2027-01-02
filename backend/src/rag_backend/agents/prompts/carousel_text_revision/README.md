# `carousel_text_revision/` prompt domain

A person read the written slides and asked for something. The writer answers with the texts that change, in each
language, and with what it says to the person. The code keeps every other text as it was. It names no sector, so every
prompt pack shares it.

## v1

- `revise.yaml`: the texts with their limits, the wish, the earlier wishes, the facts and the author's own story, each as
  delimited data.
- `repair.yaml`: sent back when a text changed in one language only.

## v2

- `revise.yaml`: as v1; when the end of the facts was cut off the writer is told, and does not refuse for that. `repair.yaml`
  stays in v1.

## v3

- `revise.yaml`: as v2, with the texts of the sources next to the facts that sum them up. Each one is data of its own, under
  its number and its site. A correction wins over a page, and what a page tells in the first person is not the author's.

## v4

- `revise.yaml`: as v3; the writer goes through a wish part by part, names in `stayed` the named slides that did not change,
  and says for each part that was not done which one and why. It says where the caption and the article are changed.
  It is told the numbers no slide has. A list never says one point twice: a point taken from a slide that needs it is
  replaced by another one the texts and facts support, or the writer says that the slide needs that many.
- `repair.yaml`: as v1, and sent back too when a named slide was left out without a word.
