# business/v3

`persona_enforce`, `persona_evaluate` and `slide_fix` of the `business/v3` pack; its other prompts are the ones of `business/v2` and
`business/v1`.

What changed, after the first carousels written in the whole studio:

- `persona_enforce` may only change the wording. It used to end most slides with the same advice, which the slide did
  not have.
- `persona_evaluate` no longer lowers a slide for not saying what to check, which asked for the same advice again. It
  accepts a last slide that only invites, and lowers an unexplained term and a title that misleads.
- `slide_fix` reads the source the slide cites and corrects the slide from it. A note from the judge changes words, never
  what the slide says: one had turned "the half due to the spouse" into "half of the spouse's share".
