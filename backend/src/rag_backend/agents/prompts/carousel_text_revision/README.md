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
