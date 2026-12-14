# Carousel "Ponto de Vista" prompts, v5

Only `content.yaml` has a v5; it renders from `POV_PROMPT_CONTENT_VERSION`.
The outline renders from `v2` (`POV_PROMPT_OUTLINE_VERSION`), the hook from
`v2` and the caption from `v1`. v4 `content.yaml` is kept for rollback.

Changes from `v4/content.yaml` (prod carousels of 2026-12):

- **Specific headings.** v4 told the pov slide to write "Por que eu digo isso",
  and 21 of the last 40 carousels used it as the slide 3 heading. Every heading
  is now a specific claim; generic labels ("Por que eu digo isso", "Minha
  leitura", "O fato em uma frase", "Checklist" alone…) are forbidden, and two
  headings never open with the same two words or follow the same pattern.
- **Depth.** pov, point and twist bodies carry new information: the mechanism
  and the concrete consequence for whoever builds software, close to the body
  limit without passing it, never a restated thesis.
- **Varied openings.** No "Eu vejo...", "Eu leio isso como...", "Eu não trato X
  como Y" formula (the v4 examples the model copied).
- **Standalone checklist items.** The save slide renders only item titles, so
  every title is a complete action; a sentence is never split between title
  and body, and the items never go in the body as paragraphs (prod carousel
  8a380e59 slide 8 showed "Registre tempo gasto em").

The never-invent rule, the inline limits, the voice rules and the return
contract are unchanged.
