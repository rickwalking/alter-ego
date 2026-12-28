# `picture_wish/` prompt domain

The designer reads what a person wants of the pictures of a carousel. It names no sector, so every studio shares it.

## v1

- `read.yaml`: which slides get another picture and what each one shows, which stay, and what cannot be done.

## v2

- `read.yaml`: says which part of a wish is not done; sends "the same, only without X" to the editor, where the present
  picture is changed; never draws a real person.
- `slide.yaml`: the wish for one slide in the editor: a new picture, a change of the present one, or a question back.
- `edit.yaml`: what the image model is told when the present picture is changed.

## v3

- `slide.yaml`: knows the chosen style and the list of styles, and names "Fotografia editorial" to someone who wants real
  photos; asks back when a real photo is all they want; names the buttons for the first picture, black and white, zoom and shade instead of drawing.
- `read.yaml`: says where a slide gets another style.
- `edit.yaml`: as v2.
