# Carousel presentation policy contracts

Versioned, immutable presentation policies loaded by
`application/services/carousel/presentation_policy.py`.

## Versioning rule

**Never modify an existing policy file.** A behavior change ships a new version
file (`hero_lower_third_vN.yaml`), added to
`SUPPORTED_PRESENTATION_POLICY_VERSIONS`
(`domain/constants/presentation_policy.py`). Old versions stay valid so
in-flight and completed projects keep their frozen semantics.

| Version | Notes |
| ------- | ----- |
| `hero_lower_third_v1` | Baseline. Default for legacy NULL-version rows. |
| `hero_lower_third_v2` | AE-0312: PT casing rules + severity metadata + proper-noun list. |
| `hero_lower_third_v3` | AE-0366: sentence-case rules are BLOCKERS in PT and EN (headings, bodies, structured items); objective rubric rules `body_empty`, `closing_actions_missing`, `summary_points_missing`, `translation_not_english`, `emphasis_markup_invalid`; the `quality_rubric` (single source of truth for the drafter/translator checklist). Stamped on new carousels at creation. |

| `hero_lower_third_v4` | AE-0374 (ADR-0021): v3 + per-slide `role` for the Radar IA angle (hook, one `news` summary, `impact` slides, optional `twist`, `verdict` closing); 7 slides, or 8 with the twist; no generated artwork on the news summary, twist and verdict. Stamped on new Radar IA carousels. |
| `pov_hook_v1` | AE-0374 (ADR-0021): "Ponto de Vista". 8-10 slides (hook, rehook, pov, 2-4 points, twist, save, cta); only the point slides need artwork; POV copy budgets. Stamped on new POV carousels. |
| `hero_lower_third_v5`, `pov_hook_v2`, `educational_v2` | The three contracts above with `image_required` on every slide but the CTA (slide 1 of `pov_hook_v2` keeps the owner's photo) and `look: full_picture`: tall 1024x1536 pictures that fill the slide, no text under 24 px, a shade only behind the copy, a subject badge only when it is short, no audience line. Stamped on new carousels. A template that draws its own objects takes neither. |
| `educational_v1` | AE-0651: explains a rule without news. 7-8 slides (hook, overview, three `rule`, optional `twist`, save, cta). No generated artwork. A `rule` or `twist` slide without a citation is a blocker (`citation_missing`). Stamped on new educational carousels. |
| `story_v1` | AE-0784: one true story in scenes. 7-8 slides (hook, scene, two or three `event`, turn, meaning, cta), none of them a list. Stamped on new story carousels. |
| `curiosities_v1` | AE-0784: one surprising fact per slide. 7-8 slides (hook, four or five `fact`, recap, cta). A `fact` slide without a citation is a blocker (`citation_missing`). Stamped on new curiosities carousels. |

## Look (`look`)

How the slides are drawn: `classic` (the default) or `full_picture`
(`css/full_picture.py`). The look is part of the contract, so a carousel made before
keeps the slides it was approved with, and a new render of it draws the same.

## Slide-count ranges and roles (`slide_count_min/max/default`, `role`, `optional`; v4+)

A ranged contract lists its LONGEST sequence (`slide_count` = `slide_count_max`)
and marks the droppable slides `optional: true` (exactly `max - min` of them).
`expand_policy_for_count` (`presentation_policy_range.py`) keeps the first
optional slides, drops the last ones and renumbers; `project_policy()` sizes a
project's contract to `project.slide_count` (or `slide_count_default`). Every
`role` maps to an existing slide type (`domain/constants/presentation_roles.py`),
so the per-slide validators, casing rules and translation keep working; roles
are stamped onto an outline **by position**, never taken from the model. A
contract either gives every slide a role or none.

## Severity metadata (`rule_severities`, v2+)

Each violation code maps to `blocker` or `warning`. A report blocks approval
only when a blocker-severity violation remains; warnings surface in the review
panel without blocking. The loader asserts every casing rule under `casing.rules`
carries an explicit severity here — a missing tag fails the load (it can never
silently unblock a rule). The code-level default for an absent severity is
`blocker`.

## Proper-noun list (`casing.proper_nouns`, v2+)

**Maintenance ownership: content/editorial.** To enforce a new product or brand
name's canonical casing (e.g. a new model name), add it to
`casing.proper_nouns` in `hero_lower_third_v2.yaml`. This is a policy edit —
**no code deploy is required**. Seeded with `Claude` and `Anthropic`.
Per-project overrides are a non-goal.

## Slide-type exemptions (`casing.rules[].exempt_slide_types`)

A stylistic all-lowercase slide type can opt out of a casing rule by listing its
slide type under that rule's `exempt_slide_types`. An exempted slide produces no
casing violation and receives no casing repair for that rule.

## Quality rubric (`quality_rubric`, v3+)

The checklist the content drafter and the EN translator must satisfy, rendered
into their prompts (with a self-check step) by `render_quality_rubric()`. Each
item lists the validator `rule_codes` that enforce it; the loader fails when a
listed code has no severity in `rule_severities`, and
`test_every_rubric_rule_code_has_a_firing_validator` seeds one violation per
code. Edit the rubric here, not in the prompt files.

A v3 content build also capitalizes lowercase sentence starts BEFORE validation
and marks each repaired field (`casing_repairs` on the localized slide). Those
markers stay blocking until the slide is regenerated or the reviewer edits that
locale, because the first-letter repair cannot restore lowercased proper nouns.
