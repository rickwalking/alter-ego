# `image_style/` prompt domain

What the image model is told about a style. The six older styles are in `image_style_strategies.py`; a new one goes here.

## v1

- `photo_editorial.yaml`: a realistic editorial photograph. Ground and accent come from the carousel's palette.
- `photo_moment.yaml`: the scene of a photograph when nobody described one and only the slide's title is known. The kind
  of picture changes from slide to slide, and each carousel starts at another kind.
