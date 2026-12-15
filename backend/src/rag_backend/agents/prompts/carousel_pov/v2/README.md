# Carousel "Ponto de Vista" prompts, v2 (AE-0580)

Only `hook.yaml` has a v2; every other prompt of the family still renders from
`v1` (`POV_PROMPT_VERSION`), while the hook renders from `POV_PROMPT_HOOK_VERSION`.

Changes from `v1/hook.yaml`:

- New `recent_hooks` variable: the owner's recent slide-1 openings, listed as
  data the model must not reuse — neither the phrases, variations of them, nor
  the formulas they already used.
- New mandatory diversity rule: the five candidates must sound clearly
  different from one another, in formula and sentence construction.

The never-invent rule, the thesis rule and the size limits are unchanged.

## `outline.yaml` (v2)

The outline renders from `v2` (`POV_PROMPT_OUTLINE_VERSION`); `v1/outline.yaml`
is kept for rollback. Changes from v1:

- Titles become the slide headings, so each is a specific claim; the role
  labels the v1 text gave as examples ("Por que eu digo isso", "a leitura do
  autor", "o fato em uma frase") are now forbidden as titles.
- 2 or 3 concrete key points per slide (mechanism, a software example, the
  consequence), never the thesis restated.
- Save-slide key points use "Complete action: why or how", so a fill from the
  outline splits at the colon instead of mid-sentence.
