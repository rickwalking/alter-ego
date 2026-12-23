# business/v3

`persona_enforce` and `persona_evaluate` of the `business/v3` pack; its other prompts are the ones of `business/v2` and
`business/v1`.

What changed, after the first carousels written in the whole studio:

- `persona_enforce` may only change the wording. It used to end most slides with the same advice, which the slide did
  not have.
- `persona_evaluate` no longer lowers a slide for not saying what to check, which asked for the same advice again. It
  accepts a last slide that only invites, and lowers an unexplained term and a title that misleads.
