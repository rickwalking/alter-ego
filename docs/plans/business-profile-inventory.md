# Business profile inventory

What the carousel pipeline takes for granted about Pedro today, and where it goes. Paths are relative to
`backend/src/rag_backend` unless they start with `frontend/` or `ops/`. Companion to the
[plan](business-profile-generalization.md) and [ADR-0032](../decisions/0032-business-profiles-as-frozen-data.md).

Classes:

- **core**: neutral mechanism, stays shared.
- **profile**: the value is about one owner or niche and must come from the business profile.
- **legacy**: text written for Pedro. It stays byte-identical in the `legacy` prompt pack; other profiles get their own.

The personal output is frozen in `backend/tests/snapshots/personal`. After a change Pedro asked for, run
`uv run python -m tests.support.personal_baseline` in `backend/` and review the diff. New prompt files and versions may be
added freely; changing or removing a committed one fails the test.

## Carousel prompt callers

| Caller | Prompt domain and names | Version comes from | Class | Ticket |
|---|---|---|---|---|
| `agents/outline_agent.py` | `carousel` outline | the pack of the carousel's profile; `CAROUSEL_PROMPT_VERSION_V3` still names the contract's instructions | legacy | AE-0652 |
| `agents/cited_outline.py` | `carousel_outline_repair` cited_outline | `_REPAIR_VERSION` (v1); `_REPAIR_VERSION_CHECKED` (v2) with claim rules | core, shared by every pack | none |
| `agents/outline_revision.py` | `carousel_outline_revision` revise, repair | a constant (v1) | core, shared by every pack | none |
| `agents/text_revision.py` | `carousel_text_revision` revise (v3), repair (v1) | constants | core, shared by every pack | none |
| `agents/text_revision.py` | `carousel_story_check` check | a constant (v3) | core, shared by every pack | none |
| `agents/picture_wish_reader.py` | `picture_wish` read | a constant (v3) | core, shared by every pack | none |
| `modules/slide_editor/infrastructure/picture_designer.py` | `picture_wish` slide, edit: one picture asked for in the slide editor | a constant (v3) | core, shared by every pack | none |
| `application/services/carousel_template/prompts.py` | `image_style` photo_editorial, photo_moment: the look and the scene of a photograph | `IMAGE_STYLE_PROMPT_VERSION` (v1) | core, shared by every pack | none |
| `agents/research_judge.py` | `research_judge` fit, wish (v1, and v4 for companies), settle (v3) | constants | core, shared by every pack | none |
| `agents/hook_answers.py` | `carousel_hook` shorten (v1) | constants | core, shared by every pack | none |
| `agents/pov_outline_mixin.py` | `carousel_pov` and `carousel_pov_news` outline, hook; `carousel` hook | the pack of the carousel's profile | legacy | AE-0652 |
| `agents/content_draft_agent.py` | `carousel` content; `carousel_pov` and `carousel_pov_news` content | the pack of the carousel's profile | legacy | AE-0652 |
| `agents/written_points.py` | `carousel_points` request, added after the news content prompt on a slide that shows a list | `POINTS_PROMPT_VERSION` (v3) | legacy pack only: the other prompts ask for their points | none |
| `application/services/carousel_template/prompts.py` | `carousel` caption, slide_translations; POV captions | the pack of the carousel's profile | legacy | AE-0652 |
| `agents/prompts/team_notes.py` | `studio_team/v1/way_of_working.yaml`, before the prompt of a step the studio gave instructions for | v1 | core (the text is the studio's own data) | none |
| `modules/slide_editor/infrastructure/model_writer.py` | `slide_reword/v1/reword.yaml`, other words for a selection in the slide editor | v1 | core (the voice is the carousel's own) | none |
| `modules/autopilot/infrastructure/cover_eye.py` | `found_cover/v1/keywords.yaml` and `judge.yaml`: what to search for the cover of a news carousel, and which found photo fits | v1 | core (describes pictures, writes nothing a reader sees) | none |
| `agents/prompts/pack_render.py` | `carousel_author/v1`: the personal outline, hook, content and captions for a persona that is not the studio's own, listed in `agents/prompts/packs/author/v1.yaml` | the pack, by `PromptScope.prompt_files` | core: no trade is assumed | none |
| `agents/prompts/pack_render.py` | whatever the pack file names; `agents/prompts/packs/legacy.yaml` holds today's versions | the pack | core | none |
| `application/services/carousel_template/prompts.py` | `carousel` slide_fix | the pack of the carousel's profile; `SLIDE_FIX_PROMPT_VERSION` for the personal pack | legacy: writes in first person | AE-0652 |
| `application/services/carousel_template/prompts.py` | `carousel_autofix`, `carousel_gate_repair`, `carousel_copy_budget` | `AUTOFIX_`, `GATE_REPAIR_`, `COPY_BUDGET_`, `COPY_BUDGET_LIMITS_PROMPT_VERSION` | core, shared by every pack; the voice guide they receive comes from the pack | AE-0652 |
| `application/services/carousel_template/prompts.py` | `carousel` title_prompt, content_prompt | literal `v2` | legacy, no caller left | none |
| `agents/pov_persona_context.py` | `persona_pov` context | `PERSONA_POV_PROMPT_VERSION` (v1) | core (renders persona data) | none |
| `agents/persona_agent.py` | `persona` evaluate, enforce | the pack of the carousel's profile; default `v1` for the personal pack | legacy: asks for personal stories | AE-0652, AE-0656 |
| `agents/carousel_rubric_judge.py` | `carousel_rubric` criteria, evaluate | `RUBRIC_PROMPT_VERSION` (v1); `RUBRIC_PROMPT_VERSION_SOURCED` (v2) with claim rules | core (renders rubric data) | none |
| `agents/cover_generation_prompts.py` | `cover_generation` generate, edit | default `v1` | legacy: cover from the owner's photos | AE-0653 |
| `agents/cover_prompt_prompts.py` | `cover_prompt` ideas | `PROMPT_COVER_PROMPT_IDEAS_VERSION` (v2) | legacy | AE-0653 |
| `agents/palette_prompts.py` | `palette` generate | default `v1` | core | none |
| `application/services/carousel_refinement.py` | `refinement` image_rewrite, design_css | literal `v1` | core | none |
| `application/tools/carousel/refine_copy.py` | `refinement` copy_rewrite | literal `v1` | core | none |
| `modules/autopilot/application/feedback.py` | `autopilot` revise_feedback | module constant | core | none |
| `modules/generation_queue/application/owner_retry_feedback.py` | `owner_retry` retry_feedback | `RETRY_PROMPT_VERSION` (v1) | core | none |

## Prompt callers outside the carousel path

| Caller | Prompt domain and names | Version comes from | Class | Ticket |
|---|---|---|---|---|
| `agents/alter_ego_agent.py` | `alter_ego` system | `ALTER_EGO_PROMPT_VERSION` (v5) | legacy: speaks as Pedro | AE-0663 |
| `agents/rag_agent.py` | `rag` system | literal `v1` | core | AE-0663 |
| `agents/blog_writer/agent.py` | `blog` system, draft, rewrite, judge | `PROMPT_VERSION` (v2) | legacy | AE-0663 |
| `agents/blog_editor_prompts.py` | `blog` image_prompt, translate_section | default `v1` | core | AE-0663 |
| `agents/quality_agent.py` | `quality` evaluate, improve_suggestions, eeat | default `v1` | core | none |

## Prompts written in Python

| Where | What | Class |
|---|---|---|
| `domain/constants/ai_agents.py` | `PROMPT_SOURCE_SYNTHESIS` (used by research), `PROMPT_EDITORIAL_CAPTION_FALLBACK` (caption with no headings) | core |
| `domain/constants/ai_agents.py` | `PROMPT_OUTLINE_GENERATION`, `PROMPT_CONTENT_DRAFT`, `PROMPT_EDITORIAL_SLIDE_TRANSLATIONS` | legacy, no caller left |
| `agents/persona_agent.py`, `agents/quality_agent.py` | one-line fallbacks when the registry fails | core; a strict pack must fail instead (AE-0650) |
| `agents/alter_ego_agent.py` | `_ALTER_EGO_FALLBACK_PROMPT`, "You are the AI version of Pedro Marins" | legacy (AE-0663) |
| `agents/subagents/constants.py` | `RESEARCHER_PROMPT_HEADER` | core |
| `application/services/carousel_refinement.py` | image and CSS rewrite fallbacks | core |
| `application/services/carousel/editorial_workflow_generators.py` | re-draft notes for duplicate and unparsable slides | core |
| `infrastructure/llm/json_utils.py` | `JSON_REPAIR_PROMPT` | core |

## Skill files and contracts

All under `agents/skills/`. The instruction loader puts parts of them in front of the drafting and outline prompts.

| Files | Class | Note |
|---|---|---|
| `carousel-pipeline/_shared/*.md`, `phases/{outline,content,images,design,final-review}/SKILL.md` | legacy | mixes neutral rules with the neon look; AE-0652 selects them by pack |
| `carousel-pipeline/phases/research/SKILL.md` | legacy | prefers technology sources (AE-0656) |
| `carousel-pipeline/contracts/hero_lower_third_v1..v4.yaml`, `pov_hook_v1.yaml` | legacy | `educational_v1.yaml` sits beside them (AE-0651) and is core |
| `carousel-refinement/SKILL.md`, `knowledge-base/SKILL.md` | core | no Python code reads them |

## Identity written in the renderer

Every row is class **profile**. AE-0649 moved them all to the profile stored on the carousel.

| Where | Value |
|---|---|
| `domain/constants/carousel_cta.py` | default handle `pedromarins.ai`; "eu traduzo IA em decisões reais" and its English version |
| `application/services/carousel_template/strategies/cta.py`, `application/services/carousel_template/strategies/cta_follow.py` | name, site, avatar. The site is printed even when the project sets its own creator |
| `application/services/carousel_template/html_template.py` | caption author falls back to `pedromarins.ai` |
| `application/services/carousel_template/pov_shell.py`, `application/services/carousel/content_mode_brief.py` | footer and prompt handle fall back to the default handle |
| `application/services/carousel/carousel_export_assets.py` | copies `about-pedro.jpg` into every export |

## Theme, image style and persona defaults

| Where | Value | Class | Ticket |
|---|---|---|---|
| `domain/constants/carousel_themes.py` | brand and category keyword tables, all technology; an unmatched topic gets a neon theme by hash | profile | AE-0653 |
| `application/services/image_style_strategies.py` | six OpenAI artwork styles | legacy | AE-0653 |
| `application/services/carousel_template/css/` | neon shell stylesheet | legacy | AE-0653 |
| `infrastructure/external/playwright_export.py`, `infrastructure/external/playwright_export_pov.py` | type sizes injected at export for the neon classes | legacy | AE-0653 |
| `modules/autopilot/domain/carousel_defaults.py` | Scout style and palette rotation | profile | AE-0660 |
| `domain/models/persona.py` | default persona "Pedro's Professional Voice", cybersecurity expertise | profile | AE-0656 |
| `modules/autopilot/pov_constants.py`, `modules/autopilot/infrastructure/project_inputs.py`, `modules/editorial/infrastructure/pov_inputs.py` | the persona named "Pedro" is the fallback | profile | AE-0649 |
| `domain/constants/blog_generation.py` | `BLOG_DEFAULT_PERSONA_NAME = "Pedro"` | profile | AE-0663 |
| `ops/grokbot/grok-bot/v3/routine.md` | AI searches and developer audience | profile | AE-0660 |

## Frontend defaults

| Where | Value | Class | Ticket |
|---|---|---|---|
| `frontend/src/constants/create.ts` | `DEFAULT_PERSONA_NAME = "Pedro"`, default artwork preset, modes offered | profile | AE-0657 |
| `frontend/src/app/dashboard/create/use-default-persona.ts` | preselects that persona | core | AE-0657 |
| `frontend/src/components/organisms/neon-sidebar-user-footer.tsx`, `frontend/src/app/login/login-chrome.tsx` | Pedro's photo and name in the studio | profile | AE-0657 |
| `frontend/src/constants/site-metadata.ts`, `frontend/src/constants/social.ts`, `frontend/src/constants/api.ts`, `frontend/src/app/layout.tsx`, `frontend/src/components/layout/public-header.tsx`, `frontend/src/i18n/locales/*.json` | public site name, links and biography | profile | AE-0663, AE-0664 |

## Publish paths

Each path calls the publication check before its last step. `ensure_profile_can_publish` needs both the profile the deployment runs now and the one frozen with the carousel. `test_publish_paths_are_guarded_ae0658.py` fails when a function sends something out, or marks a row public, without the check.

| Path | Where it is checked |
|---|---|
| Publish button, site schedule, site release | the route, then `load_instagram_publish_target` or `release_public` |
| Telegram buttons and typed times | `FinalReviewApproval.approve_project`, before the final review is approved |
| Scheduled job and autopilot | `PublishingCarouselSource.load`, on every attempt |
| Story image | `prepare_story_image` |
| Every write to Instagram, reels included | `ensure_graph_write_allowed`, right before the request |
| Every write to Meta ads | `GraphCaller.post`, right before the request |
| New repost and boost requests | the route |
| Blog post: publish, schedule, due sweep | `ensure_post_can_publish` |
| Gallery, viewer, images, public blog | `publishable_carousels` and `may_publish` |

A refusal answers 409 `profile_publication_not_allowed` and is stored in `workflow_audit_log` as `publication.refused`.

## What the frozen baseline covers

| Files | Content |
|---|---|
| `prompts/<mode>/*.txt` | the exact text sent to the model for outline, hook, every slide, caption and translation. Each file holds the first call in full, then the changes from call to call |
| `prompts/shared/*.txt` | research, persona scoring and enforcement, rubric scoring |
| `html/<mode>.<pt or en>.html`, `html/<mode>.css` | the page the exporter screenshots |
| `html/layouts.*.html`, `html/export_*.js` | every registered slide layout and the export type sizes |
| `rules/*.json` | resolved contracts, theme choices, artwork prompts |
| `sources.json` | checksums of all prompt, skill and contract files, prompt constants and inline prompts, including those not rendered above |

Not covered: pixels, model answers, and the frontend. The chat fallback in `agents/alter_ego_agent.py` is outside the
carousel path and is not frozen.
