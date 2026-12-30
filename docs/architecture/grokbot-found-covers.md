# Found covers: contract for the scout and how they work

For: GrokBot Scout, routine v4. Decision: [ADR-0043](../decisions/0043-found-covers-for-news.md).
A backend without this change refuses a batch with `cover_search` (422, unknown key).

## 1. Topic field `cover_search`

Optional, in every mode:

```json
"cover_search": { "keywords": [
  { "pt": "sede do Google", "en": "Googleplex" },
  { "pt": "data center", "en": "data center" }
] }
```

| Rule | When it is broken |
|---|---|
| 1 to 4 sets, each with `pt` and `en`, 2 to 60 characters, no other keys | 422 for the batch |
| Plain words: letters, digits, spaces and `. , ' & + -` inside; no URL | that topic only: `cover_keywords_invalid`, `field` = `cover_search.keywords[1].en` |

`cover.asset_id` ([cover asset contract](grokbot-cover-asset.md)) works as before and may stand beside it.

## 2. What a topic gets on slide 1

| Topic | Slide 1 |
|---|---|
| `news_analysis`, `pov_news`, with or without `cover_search` | found cover |
| any other mode with `cover_search` | found cover |
| `pov` without `cover_search` | the photo of the person, as before |

A found cover is, in this order: what the owner chose, the screenshot sent with the topic, a photo of a free library with its
credit, a designed cover. An `ai_image` sent with the topic is offered as a button and never used by itself.

A business whose template draws its own cover without a picture (`etiqueta`) gets none of this.

## 3. The review on Telegram

The text names the cover, its author, licence and page. For a company it adds the note on rights.

| Button | Callback | When |
|---|---|---|
| `🔎 Outra foto` or `🔎 Usar uma foto livre` | `ap:fp:<run>` | another photo fits, at most 3 changes |
| `🎨 Capa desenhada` | `ap:fd:<run>` | slide 1 is not the designed cover |
| `📸 Minha foto` | `ap:fo:<run>` | the owner is a person with a slide-1 photo |

A tap moves the run to `reworking`; the worker changes slide 1 and sends a new review. A tap on a run in any other state
changes nothing. The menu of saved covers, which show a person, is not in this review.

The dashboard has no such buttons. Its editor changes slide 1 with the same libraries ("Fotos livres").

## 4. Data and logs

- Table `autopilot_found_covers`, one row for a topic: the searches, the photos that fit, how many were shown, the owner's
  choice, the stored covers. Created at startup when it is missing (revision `a3d5c7e9f1b2`); no new column elsewhere.
- `carousel_projects.slide_cover` has two new kinds, `photo` (with author, licence and page) and `designed`.
- Log `autopilot.found_cover` with `outcome`: `searched`, `photo_taken`, `photo_not_taken`, `library_silent`,
  `model_did_not_see`, `model_failed`, `search_failed`. Traces in Langfuse: phase `found_cover`, agent `cover_finder`.
