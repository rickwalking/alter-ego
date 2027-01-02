# carousel_news_sources prompts

## v1

| File | Rendered by | Purpose |
|---|---|---|
| `cite.yaml` | `cited_outline.news_sources_prompt`, after the outline prompt | Asks a news outline for the source of each fact, when the studio's profile wants one per claim and there is a source to name. |

Code checks the answer (`cited_outline.sized_outline_parser`): an outline whose
news slide names no known source is refused and repaired.

Change a template by adding a new version folder; never edit one in place.
