# `slide_reword/` prompt domain

The writer of a studio changes a few words of one slide, from the slide editor.

## v1

- `reword.yaml`: the selected words, the text around them, the slide and what the person asked for, each as
  delimited data. How the studio writes and what it told its writer come with it. The answer holds the new
  words only: the server puts them into the stored text and checks the slide.
