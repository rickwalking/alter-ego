# carousel_sources prompts

## v1

| File | Rendered by | Purpose |
|---|---|---|
| `known_sources.yaml` | `ContentDraftAgent.with_sources` | The pages a slide may name, each with its publisher, author, date and address as far as they are known. Left out when the carousel has no page. |

Code checks every source line after the draft (`domain/source_lines.py`), so a
name or a date that is not known never reaches the slide.

Change a template by adding a new version folder; never edit one in place.
