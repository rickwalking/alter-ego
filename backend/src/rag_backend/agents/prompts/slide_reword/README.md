# `slide_reword/` prompt domain

The writer of a studio changes a few words of one slide, from the slide editor.

## v1

- `reword.yaml`: the selected words, the text around them, the slide and what the person asked for, each as
  delimited data. How the studio writes and what it told its writer come with it. The answer holds the new
  words only: the server puts them into the stored text and checks the slide.

## v2

- `reword.yaml`: the words are the same as in v1; only `max_tokens` changes, from 1024 to the 32000 of the other
  writing prompts. The fast models think before they answer and that counts too: with 1024 there was sometimes
  nothing left for the words. The time limit of the writer still ends a long answer.

## v3

- `reword.yaml`: as v2, with the same text in the other language of the carousel. The answer makes the same change there, or
  leaves it empty when the person speaks of one language only. A text without another language reads as in v2.
