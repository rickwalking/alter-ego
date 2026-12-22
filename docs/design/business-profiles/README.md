# Business profiles: design reference (beta)

Reference for the presentation beta. The insurance name, handle and mark are placeholders.

| File | What it is |
|---|---|
| [`deck-seguros-de-vida.html`](deck-seguros-de-vida.html) | The insurance carousel, 8 slides at 1080 x 1350. Hand-built reference, **not** pipeline output |
| [`studio-novo-carrossel.html`](studio-novo-carrossel.html) | "Novo carrossel" as each deployment shows it. The bar at the bottom compares the two and is not part of the product |
| [`slides/`](slides) | Renders of the insurance deck |
| [`baseline/`](baseline) | Today's official renderer: `pedro_*` is the look to preserve; `seguros-renderer-atual.webp` shows what an insurance project gets today |
| [profiles](../../../backend/src/rag_backend/modules/business_profile/infrastructure/profiles) | Profile data, loaded by the backend |

## Visual idea: a etiqueta

Families in Brazil put name labels on lunchboxes, mugs and notebooks. A life policy is also a thing with
a name written on it. The label carries the argument on every slide: a name crossed out, a label torn in
two, a label outside the inventory folder. No shields, umbrellas, stock families, navy or gold.

- **Color.** Full palette, one drenched ground per slide: goiaba, mata, céu, louça. Pencil yellow is only for small objects.
- **Type.** Gabarito for everything typeset. Gochi Hand only for what a person would have written on a label.
- **Shape.** Cut paper with uneven edges and light grain. No drop shadows.
- **Layout.** Object above, copy below on most slides. The summary and the checklist break that on purpose.
- **Citations.** A slide that states a rule names the article in its footer.

Generated images are not used in this template. The model picks an object from a fixed library and writes
the label text; code draws it. That keeps decks consistent and makes the common AI-image failures impossible.

The template is `application/services/carousel_template/etiqueta`. Objects are SVG files with label slots in
`etiqueta/objects`; `domain/slide_objects.py` lists them for the model with their label limits. To add one,
add the file, its entry there and the grounds it reads on in `etiqueta/library.py`.

## Slop rules

From the "Anatomy of Slop" reference. "Gate" means a deterministic check can fail the deck.
Neon Shell, the personal template, is a deliberate identity and is exempt.

| Pattern | Rule for new templates and the studio | Check |
|---|---|---|
| Gradient and glow buttons | No gradient fills, no glow. A slide has no fake button | Gate |
| Emoji as icons | None. Use a drawn object or nothing | Gate (exists) |
| Heavy shadows | No `box-shadow` or `drop-shadow` on slides | Gate |
| Boring layouts | At least 3 compositions per deck; never 3 equal ones in a row | Gate |
| Verbose and dense | Template copy budgets; one idea per slide | Gate |
| Everything in cards | No bordered container around text unless it depicts an object (label, sheet) | Gate |
| Glassmorphism | No `backdrop-filter` | Gate |
| Rounded everything | Radius up to 10 px on slides, 6 px in the studio | Gate |
| Inconsistent spacing | 84 px side margins; footer baseline fixed | Gate (geometry) |
| Basic fonts | The template's declared fonts must have loaded; a fallback fails the export | Gate |
| No hierarchy | Heading at least 2x the body size; one heading per slide | Gate |
| Chart-library colors | Any data mark uses the profile palette | Gate |
| Purple, indigo, muted amber | Only palette colors may appear | Gate |
| Gradient orbs | No radial gradients | Gate |
| No organic shapes | Illustrated slides use the object library | Gate |
| Side borders | No accent border on one side | Gate |
| Floating animation | Slides are static; studio motion only for state, up to 250 ms | Review |
| Neon on dark | Not available to new templates | Gate |

Copy has its own tells. These block as well: sector clichés listed in the profile, "não é só X, é Y"
constructions, a heading that could sit on any topic, three-item lists written only for rhythm, and dashes
used as punctuation (already enforced).

The rules run when the profile's `gates.slop` is `blocking`:

- **Copy** (`domain/slop_copy.py`, `services/carousel/slop_gate.py`): checked with the claim rules after drafting, at
  every approval from the content gate on and after every edit. The repair loop gets the field and the fix, up to three
  times; what is left blocks the approval.
- **Visuals** (`infrastructure/external/playwright_slop.py`): measured on the computed styles before the slides are
  captured. The template draws every slide, so a finding means the template or a style override changed; nothing is
  rewritten and the export stops.
- **Codes and fixes**: `domain/constants/slop_rules.py`. The paper grain and the filters that only displace an edge are
  allowed.
- **Languages**: when the loop changes what a Portuguese field says, it translates the English again. If that fails, both
  go back to what they said and the deck stays blocked.
- **Limits**: a heading blocks when it is on a list of known empty ones. One that shares no word with the topic, the
  sources or the opening heading is only a warning, because plain headings such as "Peça por e-mail" do that too. The
  visual rules do not look inside images and cannot tell a drawn label from a drawn button. Three-item lists count only when they are three one-word sentences, because a list of three real
  things is ordinary. The caption and the posts are checked for the profile's banned phrases, not for the other rules.

A clean gate does not mean a good deck. The owner still reviews every one.

## Studio

Neutral chrome, one action color, native controls. The screen shows what comes from the profile and says
when publication is off. Each deployment serves one profile, so there is no switch. The mock uses the neutral
chrome for both so they can be compared; the personal deployment keeps the current Neon dashboard.

## Facts on the slides

Checked on 2026-12-22 against the text of Lei 15.040/2024: arts. 113 and 114 (free choice and replacement of
the beneficiary; the insurer that was not told is released by paying the former one), 115 (no valid
beneficiary), 116 (not inheritance) and 122 (cannot be seized). The insurance company must approve the
wording before it is presented or published (AE-0656).
