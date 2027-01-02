# Slide design families

A design family is a complete look for the slides of a carousel: composition, lettering, colours and the place of the
picture. A person picks one when creating a carousel, in the personal studio or for a company. Without a choice the studio's
own design draws the slides, exactly as before. The decision is [ADR-0040](../decisions/0040-slide-design-families.md).

A family draws the **inside** of a slide. The page, the fonts, what a person changed in the editor and the checks of the
export are shared.

## Where things are

Everything is under `backend/src/rag_backend/application/services/carousel_template/families/`.

| File | What it does |
|---|---|
| `contract.py` | What a family gets (`FamilySlide`) and gives back (`DrawnSlide`) |
| `reading.py` | Turns the stored slides into `FamilySlide`s |
| `deck.py` | The page around the slides: fonts, looks, moves, colours, signature |
| `blocks.py` | Texts, picture, label, photo credit and list items with every attribute the editor reads |
| `foot.py` | The strip with the source or a company's notice, and where the room of a slide ends |
| `signing.py` | A line of the signature, and the portrait or the logo of the last slide |
| `brand.py` | The colours of a company by what they can do, the accent as it was given (`own`), and the tools to keep them readable |
| `drawn_words.py` | The texts a reader sees, for the final review of a company |
| `spoken.py` | A text without its marks, and the words its author set in bold |
| `kit.py` | All of these tools in one place: a family imports from here and from its own folder |
| `type_fit.py` | The largest type size at which a text fits, from measured letter widths |
| `registry.py` | The families by name |
| `cartaz_de_feira/` | The street-market poster, the first family |
| `parede_de_numeros/` | The wall of numbers: a chart as large as the slide, with the photo seen through it |
| `legenda_de_filme/` | The film with subtitles: photos from edge to edge, and credits at the end |
| `o_vale_acende/` | The valley that lights up: one drawn landscape through all slides, from dusk to dawn |
| `a_rua_abre/` | The street that opens: a shop front on every slide, the heading as its sign, from a closed shop to an open street |
| `eco/` | The echo: a hill line through all slides, with a word of the slide that echoes along it |
| `scenery/` | The shared drawings: buildings, street things, window things and weather, and the words that choose them |

## Add a family

1. **Folder.** `families/<name>/` with `family.py`, which exports one `SlideFamily`, and `template.css`. Draw every
   `SlideKind`: cover, text, points, numbers, quote, closing.
2. **Name.** One constant and one entry of `DesignFamily` in `domain/constants/visual_templates.py`.
3. **Registry.** One entry in `FAMILIES` in `registry.py`.
4. **Letters.** For every font and weight:
   `cd backend && uv run python -m rag_backend.scripts.measure_font_widths "<Font>" <weight>`.
   It writes a small JSON of widths. A font that the app does not offer yet is first added by name to
   `domain/slide_fonts.py`; no font file is stored.
5. **Contract.** Run `uv run python scripts/export_openapi.py`, because the name is part of the API.
6. **Create form.** One value and one line in `frontend/src/constants/slide-designs.ts`, a name and a description under
   `create.design.options` in both languages, and a 720 x 300 WebP of three slides in `frontend/public/slide-designs/`.
   `/public/` is ignored by git, so add the picture with `git add -f`. Use only pictures that may be published.

The tests take the families from the registry, so a new one is tested as soon as it is registered:
`tests/integration/test_slide_design_families_ae0792.py` draws nine kinds of slide with short and longest texts, in both
languages, with three and four points, with and without pictures.

They also draw a carousel as the pipeline wrote it, with more than 500 letters over a list.

No database change is needed.

## Rules

- **Texts go through `text_block` and `line`.** They carry the `data-edit` path, the marks and the size a person chose. A text
  written by hand into the markup cannot be edited. The words of a quote are the exception: they are never editable.
- **Pictures go through `picture_block`.** Filters, background and position then work.
- **Every slide has a `label_slot` and a `credit_place`** that lie over no text.
- **List items carry `feature-item`** (numbers: `stat-card`), and use `var(--accent)`, `var(--text)` and `var(--item-bg)` with
  the family's colour as fallback, so that an item can be coloured.
- **Sizes come from `fit`.** A list uses one size for all items. Never cut a text; the export refuses a slide whose text does
  not fit.
- **Large drawn letters are measured by their ink.** A number drawn as svg text is refused when its letters pass the edge,
  not when the taller box of its line does. The test fonts have the line heights of the real ones: give yours in
  `tests/support/family_pages.py`.
- **Hold what the contract allows.** The longest slide of each type, with three and with four points, must fit in both
  languages (`tests/unit/application/test_text_fits_design_ae0830.py`, which reads the limits from the contracts and tries
  every family in the registry). Add a closer composition after the others, so that carousels that had room keep theirs.
  Compare a sum of shared-out gaps with a little room for rounding.
- **Say when it does not fit.** `DrawnSlide.fits` is False when a text is too long even at its smallest size. Offer other
  compositions first with `first_that_fits`: a smaller title, then no picture. Texts follow each other down the slide, so one
  that is too long leaves at the foot and never lies on another panel.
- **No text to read is smaller than 34 pixels**, which is 12 on a phone. Only the source, the credit and a very long address in
  the signature may be smaller.
- **Every slide but the last shows `slide.source`**, with `source_block`.
- **Shapes use an explicit `fill`**, not `currentColor`: the contrast check makes all text transparent to see what is behind.
- **The closing slide** is signed from `slide.identity`. Name, handle, site and photo can each be missing.
- **Vary the composition.** `slide.turn` counts the slides of the same kind before this one; `slide.number` of `slide.total` says how far the deck
  has come.
- Give each composition a name in `DrawnSlide.composition`.

## Families that draw every slide

A family can draw all of its slides instead of asking for pictures. Add its name to `SCENE_TEMPLATES` in
`domain/constants/visual_templates.py`: no picture is then generated for it. A photo that a person chooses in the editor is
still shown, so every composition needs a place for one.

The drawings of `scenery/` are for all such families:

- `pieces.py` names every drawing. Each is a small svg under `buildings/`, `street/`, `sills/` or `far/`, stands on the lower
  edge of its box and has no colour of its own: its classes (`n`, `d`, `s`, `p`, `c`) take `--night`, `--deep`, `--sun`,
  `--pale` and `--paper` of the family. Add `SCENERY_CSS` to the css of the family. `placed(piece, Stand(...))` draws one.
- `choice.py` reads what to draw from words (`subject_words.py`). It asks no model. Give `scene_of` the `slide.subjects`: they
  are the texts as they were first written, so both languages show the same drawing. Without a word it knows it shows homes
  and a clear sky. Rain, a flash and a flood come only with a word for them.
- `sky.py` draws rain, stars, wind and a flash inside the part of the sky that has no text.

A new subject needs a line in `WORLD_WORDS` and its buildings in `WORLD_BUILDINGS`. When a person edits a text, the drawing
can change with it.

`a_rua_abre/` has its own set of things for shops (`wares/`, chosen in `trades.py`): a word that names a thing comes first,
then what the carousel is about, then quiet things such as a chair or a lamp. Food and drink need a word for them. The only
words it adds are "closed" and "open", in both languages. Do not add a thing that looks like an amount: a reader takes it for
a number of the text.

## For companies

A family is also drawn for every company, in its colours (see ADR-0040). To make that work:

- Every colour in `template.css` is a variable of `.ig-slide-inner`, and `tones` in `family.py` gives each of them from a
  `Brand`. State what is written on what: `moved(brand.strong, BLACK, away_from({sheet: READABLE_LARGE, cream: READABLE}))`.
- `brand.own` is the accent as the company gave it. Use it for the loud colour, and move it only where a text on it could
  not be read.
- A carousel keeps the look it was made with. A new one stores `visual.edition` in its profile; `brand.is_first_edition` is
  true for one without it. To change how a family that is in use draws a company, keep the earlier tones for those.
- The closing slide ends at `floor_of(slide)`, draws `notice_strip`, and uses `logo` instead of `portrait` when
  `slide.is_logo`.
- A company has no generated pictures unless a person chose them for the carousel (`visual.pictures` in its stored profile): every composition must hold up with and without one.

`tests/integration/test_company_slide_designs_ae0805.py` draws each family for companies with coral, navy, very light, very
dark, saturated, grey and single colours, with a long name and notice, and without a logo.

## Words that are drawn as art

`eco/` draws words of the slide a second time, as large letters. Which ones is decided by the fixed rules of `eco/voice.py`, with
the word lists of `eco/words.py` for each language. No model is asked, and the same texts always give the same drawing.

- **The echo** is a whole word of the title that the slide says again. It is left out when the title or a clause with the word
  denies or warns, when it is part of a name, and when it says nothing alone.
- **The statement** is the first short phrase in bold that says the same on its own: no denial, condition, question or number.
- **The struck-out rule** needs one verb that ends a rule (such as "revoga" or "repeals"), the named rule, and no doubt.

Without such a word the slide is drawn without an echo. Add a word to a list, with a test, when one is drawn that should not be.

## What a family does not use

- The theme colours. The create form says so.
- The Radar template (`strategy`), which arranges the studio design. The form hides it.

## Changing the design of an existing carousel

This is not possible today: the design is chosen at creation. It would need a route that writes `visual_template` on a draft,
a new drawing of the slides, a fresh approval and new files.

## Look at it

Render real texts, short and longest, in both languages, and compare the slides side by side. Passing checks says that a text
fits and can be read, not that the slide is good.
