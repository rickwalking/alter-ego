# Carousel "Ponto de Vista: Notícia" prompts, v2 (AE-0580)

Only `hook.yaml` has a v2; it mirrors `carousel_pov/v2/hook.yaml` for the
news-analysis voice: the owner's recent slide-1 openings arrive as
`recent_hooks` and must not be reused (phrases, variations or formulas), and a
mandatory diversity rule keeps the five candidates clearly different.

Every other prompt of the family still renders from `v1`.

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
