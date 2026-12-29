# `carousel_text_revision/` prompt domain

A person read the written slides and asked for something. The writer answers with the texts that change, in each
language, and with what it says to the person. The code keeps every other text as it was. It names no sector, so every
prompt pack shares it.

## v1

- `revise.yaml`: the texts with their limits, the wish, the earlier wishes, the facts and the author's own story, each as
  delimited data.
- `repair.yaml`: sent back when a text changed in one language only.
