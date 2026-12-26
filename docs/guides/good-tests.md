# Good tests

Tests that have caught a real mistake. **Do not delete or weaken a test listed here** without the owner's agreement. When its feature goes away, say so in the pull request.

Collected on 2026-12-26 for AE-0719 from the last 30 days: the failed CI runs of real pull requests, and the local test runs of the coding agents.

## Caught in CI

The pull request went red, and the fix was a change to the code, not to the test.

| Test | What it caught |
|------|----------------|
| `backend/tests/unit/modules/editorial/test_cover_autoselect_task_ae0590.py::TestScheduleWiring::test_schedules_the_wrapped_task_with_the_baseline` | a cover change that broke the automatic choice (AE-0689) |
| `backend/tests/unit/test_route_snapshot.py` | routes added without updating the inventory (AE-0688) |
| `frontend/src/app/layout.test.tsx`, `frontend/src/lib/company-routes.test.ts` | a site icon that broke the layout and the company routes (AE-0690) |
| `frontend/src/scripts/duplication-gate.test.ts`, `frontend/src/scripts/check-comments.test.ts` | copied code and comments against the policy (AE-0702, AE-0671) |
| the static gates `schema-drift`, `gherkin-refs`, `integrity`, `duplication`, `lint` | drift between API and frontend schemas, scenarios without a test, loosened checks |

## Caught locally

269 tests (206 backend, 63 frontend) in 134 files. Each one already existed, failed in a local run, and the next edits before the following run changed product code and not the test. This was worked out by a script from timestamps, so a few entries may be tests that failed while unrelated code was changing.

Left out: tests that failed only while they were being written (test-first work).

**`backend/tests/integration/carousel_consolidation/test_researcher_url_navigation.py`**

- `test_researcher_scrape_failure_degrades`

**`backend/tests/integration/test_audience_hours_migration_ae0404.py`**

- `test_revision_is_the_single_head_on_top_of_the_bridge`

**`backend/tests/integration/test_autopilot_cover_api_ae0418.py`**

- `test_ai_image_is_stored_as_a_cover_role_asset`
- `test_screenshot_keeps_its_size_and_canonical_source`

**`backend/tests/integration/test_autopilot_cover_autoselect_pg_ae0590.py`**

- `test_lock_version_moved_before_the_write_is_a_skip`
- `test_photo_bound_right_before_the_write_is_kept`

**`backend/tests/integration/test_autopilot_cover_gate_restart_pg_ae0615.py`**

- `test_restart_after_the_cover_succeeded_still_shows_it`

**`backend/tests/integration/test_autopilot_cover_gate_select_pg_ae0615.py`**

- `test_drive_through_to_final_review_shows_the_cover`

**`backend/tests/integration/test_autopilot_migration.py`**

- `test_autopilot_revision_is_the_only_head`

**`backend/tests/integration/test_autopilot_owner_actions.py`**

- `test_valid_secret_dispatches_and_returns_200`

**`backend/tests/integration/test_autopilot_scheduled_publish.py`**

- `test_schedule_then_due_tick_publishes_with_story`

**`backend/tests/integration/test_carousel_archived_at_ae0527.py`**

- `test_revision_sits_on_top_of_the_content_versions_index`

**`backend/tests/integration/test_carousel_phase_index_ae0520.py`**

- `test_revision_sits_on_top_of_the_palette_change_below_the_single_head`

**`backend/tests/integration/test_carousel_workflow_safety_net.py`**

- `test_snapshot_start`
- `test_snapshot_state`

**`backend/tests/integration/test_content_mode_migration.py`**

- `test_revision_chains_on_the_story_revision`

**`backend/tests/integration/test_content_versions_index_ae0506.py`**

- `test_revision_sits_on_top_of_the_phase_index`

**`backend/tests/integration/test_cover_generation_api_ae0508.py`**

- `test_confirmed_generation_stores_a_private_cover`

**`backend/tests/integration/test_cover_generation_claim_ae0508.py`**

- `test_twelve_attempts_block_the_carousel`

**`backend/tests/integration/test_cover_generation_text_ae0551.py`**

- `test_monthly_limits_refuse_a_text_only_generation`

**`backend/tests/integration/test_cover_generations_migration_ae0508.py`**

- `test_revision_is_the_single_head_on_top_of_archived_at`

**`backend/tests/integration/test_dashboard_companies_ae0685.py`**

- `test_a_company_carousel_opens_without_the_choice`
- `test_a_company_carousel_uses_no_library_photo_or_palette`

**`backend/tests/integration/test_etiqueta_export.py`**

- `test_a_broken_font_stops_the_export`
- `test_a_damaged_page_stops_the_export`
- `test_a_mark_that_does_not_load_stops_the_export`
- `test_a_page_without_slides_stops_the_export`

**`backend/tests/integration/test_export_slot_pg_ae0520.py`**

- `test_slot_waits_for_another_session_holding_the_lock`

**`backend/tests/integration/test_identity_conversation_safety_net.py`**

- `test_snapshot_admin_list_users`

**`backend/tests/integration/test_image_bridge_migration.py`**

- `test_revision_is_chained_on_top_of_insights`

**`backend/tests/integration/test_last_active_admin_lock_pg_ae0585.py`**

- `test_a_second_count_waits_for_the_first_transaction`
- `test_mutual_deactivation_leaves_one_active_admin`

**`backend/tests/integration/test_logout_other_sessions_pg_ae0593.py`**

- `test_a_second_change_logs_out_the_token_of_the_first`
- `test_a_wrong_current_password_keeps_the_stored_version`
- `test_concurrent_changes_run_one_at_a_time`
- `test_the_locked_read_serialises_two_writers`

**`backend/tests/integration/test_manual_reprocess_api_refusals_ae0552.py`**

- `test_admin_project_version_is_checked_when_supplied`
- `test_cross_owner_existing_run_is_rejected`
- `test_every_refusal_is_stable_and_has_no_side_effects`
- `test_unknown_run_is_404_without_invented_recovery_id`

**`backend/tests/integration/test_palette_timestamptz_ae0446.py`**

- `test_revision_sits_on_top_of_the_cover_below_the_single_head`

**`backend/tests/integration/test_phase4_quality.py`**

- `test_seo_analyze_endpoint`

**`backend/tests/integration/test_pov_news_quotes_migration_ae0406.py`**

- `test_revision_is_the_single_head_on_top_of_the_audience_hours`

**`backend/tests/integration/test_publish_api.py`**

- `test_status_unpublished_without_a_run`

**`backend/tests/integration/test_publish_missing_avatar.py`**

- `test_publish_now_is_refused_and_changes_nothing`
- `test_schedule_is_refused_and_stores_nothing`

**`backend/tests/integration/test_publishing_safety_net.py`**

- `test_snapshot_carousel_publish`

**`backend/tests/integration/test_reopen_review_route_pg_ae0597.py`**

- `test_a_reopened_carousel_is_approved_again_through_the_route`

**`backend/tests/integration/test_run_heartbeat_lock_pg.py`**

- `test_heartbeat_succeeds_while_the_outline_llm_runs`

**`backend/tests/integration/test_saved_cover_follow_ups_ae0702.py`**

- `test_after_a_tap_only_the_new_review_can_approve`

**`backend/tests/integration/test_saved_cover_scenes_pg_ae0688.py`**

- `test_a_scene_cover_is_saved_for_the_company_of_its_carousel`

**`backend/tests/integration/test_slide_editor_layout_ae0710.py`**

- `test_the_drawing_places_every_line_like_the_final_files`

**`backend/tests/integration/test_stale_user_write_pg_ae0596.py`**

- `test_a_stale_copy_saved_after_a_change_keeps_the_new_credentials`
- `test_admin_edits_queued_behind_a_change_never_deadlock`
- `test_an_admin_rename_waits_and_keeps_the_password_change`

**`backend/tests/integration/test_user_repository_update_pg.py`**

- `test_password_only_update_is_saved_and_returned`
- `test_update_keeps_an_explicit_updated_at`

**`backend/tests/unit/agents/test_business_prompt_pack.py`**

- `test_every_prompt_is_free_of_sector_and_person`
- `test_the_instructions_follow_the_pack`

**`backend/tests/unit/agents/test_business_voice_wiring.py`**

- `test_an_edited_slide_is_scored_with_the_company_pack`
- `test_the_slide_fix_uses_the_company_pack`

**`backend/tests/unit/agents/test_carousel_editorial_orchestrator.py`**

- `test_synthesize_research_passes_sources_through`

**`backend/tests/unit/agents/test_carousel_workflow.py`**

- `test_approved_carousel_holds_and_send_back_regenerates`

**`backend/tests/unit/agents/test_company_copy_quality_ae0677.py`**

- `test_a_slide_shows_the_points_the_model_wrote`
- `test_a_slide_that_was_not_asked_for_points_has_none`
- `test_an_unknown_icon_and_a_fourth_point_are_left_out`
- `test_the_prompt_shows_the_cited_article`
- `test_too_few_points_are_left_out`

**`backend/tests/unit/agents/test_content_gate_manual_fixes_ae0413.py`**

- `test_structured_feedback_guard_accepts_edits_on_first_gate`

**`backend/tests/unit/agents/test_feedback_learning.py`**

- `test_analyze_voice_drift_threshold_boundary_stable`
- `test_cosine_similarity_orthogonal`
- `test_get_relevant_examples_converts_int_persona_id_exact`
- `test_get_relevant_examples_uses_default_k`
- `test_suggest_improvements_converts_int_persona_id_exact`
- `test_suggest_improvements_returns_exact_top_three_sorted`

**`backend/tests/unit/agents/test_feedback_learning_mutation_kill.py`**

- `test_voice_drift_averages_all_samples`

**`backend/tests/unit/agents/test_person_text_passes_voice_ae0682.py`**

- `test_what_the_sanitizer_strips_is_no_rewrite`

**`backend/tests/unit/agents/test_persona_rescore_engine_ae0550.py`**

- `test_submit_manual_fixes_persists_the_new_score_and_clears_the_gate`

**`backend/tests/unit/agents/test_quality_agent_mutation_kill.py`**

- `test_eeat_reads_each_dimension_and_defaults_missing`
- `test_eeat_uses_fallback_prompt_on_registry_error`
- `test_evaluate_criterion_without_sources_formats_empty_list`
- `test_originality_embeds_content_then_sources`

**`backend/tests/unit/agents/test_research_enrichment.py`**

- `test_marker_deep_in_page_body_is_not_a_block_page`
- `test_unsafe_urls_do_not_consume_scrape_budget`

**`backend/tests/unit/api/test_carousel_access.py`**

- `test_loads_project_for_owner`

**`backend/tests/unit/api/test_editorial_workflow_resume_validation.py`**

- `test_edited_slides_bypass_exhausted_caps`
- `test_revise_with_edits_and_no_feedback_is_accepted`

**`backend/tests/unit/api/test_editorial_workflow_routes_sanitize.py`**

- `test_stored_xss_payload_is_neutralized`

**`backend/tests/unit/api/test_editorial_workflow_structured_feedback_gate.py`**

- `test_edited_slides_accepted_at_design_and_final_review`
- `test_edited_slides_accepted_once_checkpoint_is_content`
- `test_edited_slides_rejected_at_images_checkpoint`

**`backend/tests/unit/api/test_roles.py`**

- `test_rejects_a_user_who_must_change_the_password`
- `test_returns_user_for_valid_payload`

**`backend/tests/unit/api/test_slide_edit_field_errors_ae0403.py`**

- `test_en_strong_tags_saved_unchanged`
- `test_fixed_resubmit_succeeds_with_no_field_violations`
- `test_pt_markdown_emphasis_kept`
- `test_refused_save_returns_field_violations`
- `test_script_tag_is_stripped`

**`backend/tests/unit/api/test_slide_edit_route.py`**

- `test_rejects_non_completed_project`
- `test_sanitizes_edited_copy_on_the_wire`
- `test_successful_edit_returns_fresh_report`
- `test_typed_conflict_propagates`

**`backend/tests/unit/application/test_copy_budget_prompts_ae0588.py`**

- `test_no_character_count_outside_the_limits_block`

**`backend/tests/unit/application/test_cover_generation_ae0508.py`**

- `test_below_the_attempt_ceiling_starts`
- `test_three_used_and_failed_ones_leave_a_slot`
- `test_usage_counts_only_live_generations`

**`backend/tests/unit/application/test_editorial_workflow_redrive_ae0363.py`**

- `test_redrive_runs_the_node_with_the_project_persona`
- `test_redrive_runs_the_pending_node_and_syncs_the_row`
- `test_run_phase_redrive_never_sends_a_review`
- `test_run_phase_review_passes_every_field`

**`backend/tests/unit/application/test_editorial_workflow_resume_exact_calls.py`**

- `test_approve_skips_the_cap_and_the_correction`
- `test_content_approve_does_not_finalize`
- `test_content_revise_appends_nothing`
- `test_edited_slides_are_persisted_with_the_full_command`
- `test_graph_resume_gets_the_decision_and_a_blank_brief`
- `test_human_review_is_recorded_with_every_field`
- `test_image_revise_appends_the_note`
- `test_image_revise_without_a_note_appends_nothing`
- `test_images_approve_finalizes_the_project`
- `test_images_revise_does_not_finalize`
- `test_review_event_request_is_exact`
- `test_revise_records_the_feedback_correction_exactly`
- `test_revise_validates_the_cap_with_the_full_context`
- `test_revise_without_a_checkpoint_skips_the_cap_and_the_correction`
- `test_sse_is_published_for_the_project`

**`backend/tests/unit/application/test_editorial_workflow_resume_runner_exact_calls.py`**

- `test_every_stage_is_beaten_with_the_run_context`
- `test_fenced_mark_failed_logs_and_cancellation_propagates`
- `test_run_finished_carries_the_final_phase_status`
- `test_run_finished_without_a_status_reports_an_empty_status`

**`backend/tests/unit/application/test_editorial_workflow_resume_runner_mutation_kill.py`**

- `test_prior_state_without_phase_passes_empty_prior_phase`

**`backend/tests/unit/application/test_editorial_workflow_service.py`**

- `test_rejects_revise_when_revision_cap_exceeded`

**`backend/tests/unit/application/test_editorial_workflow_state_exact_calls.py`**

- `test_policy_version_and_review_request_are_exact`

**`backend/tests/unit/application/test_export_mutation_kill.py`**

- `test_pt_prepares_assets_for_output_dir`
- `test_untranslated_deck_renders_pt_only`

**`backend/tests/unit/application/test_foreign_carousel_refused.py`**

- `test_export_and_publish_refuse_before_any_write`

**`backend/tests/unit/application/test_phase_sync_release_ae0390.py`**

- `test_redrive_commits_the_sync_before_sse`
- `test_resume_commits_the_sync_before_events_and_sse`

**`backend/tests/unit/application/test_pov_news_pipeline_ae0406.py`**

- `test_content_prompt_hides_quotes_on_other_roles`
- `test_content_prompt_lists_quotes_on_point_slides`
- `test_pov_content_prompt_is_unchanged`

**`backend/tests/unit/application/test_pov_prompts_ae0375.py`**

- `test_content_prompt_routes_radar_v4_to_v7`
- `test_content_prompt_routes_to_pov`

**`backend/tests/unit/application/test_tool_access_loader.py`**

- `test_owner_gets_uuid_and_project`

**`backend/tests/unit/bootstrap/test_deployment_isolation.py`**

- `test_every_route_is_either_the_companys_or_personal`

**`backend/tests/unit/domain/test_life_insurance_claims.py`**

- `test_allowed_sentences`

**`backend/tests/unit/infrastructure/test_export_slot_ae0520.py`**

- `test_assets_and_pdf_build_run_in_worker_threads`

**`backend/tests/unit/modules/autopilot/test_cover_autostart_ae0581.py`**

- `test_without_telegram_the_skip_is_only_logged`

**`backend/tests/unit/modules/autopilot/test_cover_flow_ae0418.py`**

- `test_adds_the_offer`
- `test_passes_through_without_a_run_or_facts`

**`backend/tests/unit/modules/autopilot/test_cover_limit_notice_ae0687.py`**

- `test_a_refused_message_is_tried_again`
- `test_generated_covers`
- `test_second_refusal_is_silent_after_a_restart`
- `test_sends_through_telegram`

**`backend/tests/unit/modules/autopilot/test_owner_actions.py`**

- `test_approve_twice_publishes_once`
- `test_concurrent_double_approve_publishes_once`
- `test_failed_release_does_not_stay_publishing`
- `test_same_update_id_does_not_approve_again`

**`backend/tests/unit/modules/autopilot/test_pov_now_mode_slot_ae0371.py`**

- `test_pov_approve_in_now_mode_schedules_the_next_pov_slot`
- `test_radar_ia_approve_in_now_mode_publishes_now`

**`backend/tests/unit/modules/autopilot/test_pov_publish_slots_ae0377.py`**

- `test_next_slot_mode_schedules_pov_on_tuesday_noon`

**`backend/tests/unit/modules/autopilot/test_reopen_review_ae0597.py`**

- `test_a_lost_move_answers_already`
- `test_the_approve_schedules_the_run_again_at_its_time`

**`backend/tests/unit/modules/autopilot/test_review_revision_ae0594.py`**

- `test_approve_after_a_rework_from_the_newest_review`
- `test_current_reminder_publishes_at_its_revision`
- `test_slot_on_the_current_review_schedules_at_its_revision`

**`backend/tests/unit/modules/autopilot/test_saved_covers_telegram_ae0688.py`**

- `test_a_lone_cover_is_one_photo`
- `test_the_album_is_uploaded_as_numbered_photos`
- `test_the_choice_shows_a_few_numbered_covers`

**`backend/tests/unit/modules/autopilot/test_schedule_cancel_ae0370.py`**

- `test_cancel_returns_to_the_review`
- `test_next_slot_mode_schedules_on_approve`
- `test_publish_now_while_scheduled`
- `test_publish_now_while_scheduled_with_missing_carousel_fails`

**`backend/tests/unit/modules/autopilot/test_schedule_picker_ae0404.py`**

- `test_auto_scheduled_message_offers_mudar_dia_horario`
- `test_auto_slot_follows_the_audience_peak`
- `test_slot_schedules_an_awaiting_run_with_its_reason`
- `test_without_a_source_the_prior_ranks_the_slots`

**`backend/tests/unit/modules/autopilot/test_schedule_webhook_ae0370.py`**

- `test_double_tap_schedules_once`
- `test_invalid_typed_time_asks_again`
- `test_publish_now_approves_and_releases`
- `test_slot_schedules_without_release`
- `test_typed_time_schedules_with_buttons_in_a_new_message`

**`backend/tests/unit/modules/autopilot/test_story_persistence.py`**

- `test_public_carousel_is_served_without_auth`
- `test_public_carousel_without_a_story_is_404`

**`backend/tests/unit/modules/business_profile/test_carousel_profile.py`**

- `test_every_creation_of_a_carousel_is_stamped`

**`backend/tests/unit/modules/business_profile/test_profile_resolution.py`**

- `test_beta_profile_with_a_missing_part_is_refused`
- `test_beta_profile_with_every_part_is_served`
- `test_beta_profile_without_a_template_color_is_refused`
- `test_claim_rules_need_a_disclaimer`

**`backend/tests/unit/modules/editorial/test_cover_autoselect_task_ae0590.py`**

- `test_select_hook_photo_clears_slide_cover`

**`backend/tests/unit/modules/identity/test_token_version_ae0593.py`**

- `test_a_pre_versioning_token_decodes_without_tv`
- `test_a_stale_token_is_refused_like_an_expired_one`
- `test_role_guarded_user_refuses_a_stale_token`

**`backend/tests/unit/modules/image_bridge/test_image_bridge_waiter.py`**

- `test_three_requests_with_a_cap_of_two`

**`backend/tests/unit/scripts/test_carousel_visual_qa.py`**

- `test_validate_design_payload_rejects_deslize_copy`
- `test_validate_design_payload_requires_swipe_copy`

**`backend/tests/unit/scripts/test_chat_call_times_eval_ae0686.py`**

- `test_shown_times_mark_the_answer_and_never_come_from_cal_com`

**`backend/tests/unit/scripts/test_generation_queue_schema_ae0522.py`**

- `test_ddl_is_compiled_from_the_orm_table`

**`backend/tests/unit/scripts/test_generation_queue_schema_fk_ae0571.py`**

- `test_events_ddl_compiles_in_a_process_that_loaded_no_other_model`

**`backend/tests/unit/scripts/test_rebuild_hidden_posts_subprocess_ae0426.py`**

- `test_dry_run_against_the_database`

**`backend/tests/unit/scripts_ci/test_deploy_script_length_ae0633.py`**

- `test_the_ssh_script_fits_githubs_expression_cap`

**`backend/tests/unit/scripts_ci/test_export_openapi_check.py`**

- `test_committed_artifact_is_up_to_date`

**`backend/tests/unit/scripts_ci/test_meta_ads_env_ae0579.py`**

- `test_service_gets_each_meta_ads_variable_with_an_empty_default`

**`backend/tests/unit/scripts_ci/test_publish_paths_are_guarded_ae0658.py`**

- `test_every_publish_path_is_guarded_or_listed`

**`backend/tests/unit/test_route_snapshot.py`**

- `test_app_routes_match_committed_snapshot`

**`backend/tests/unit/worker/test_generation_worker_ae0522.py`**

- `test_entrypoint_ignores_a_foreign_payload`
- `test_entrypoint_maps_verdicts_to_pgqueuer_signals`

**`frontend/src/app/(public)/(marketing)/book/page.test.tsx`**

- offers LinkedIn alone without a scheduler link

**`frontend/src/app/(public)/(marketing)/marketing-latest-posts-data.test.ts`**

- gives up on a backend that accepts connections and never replies
- gives up on a reply whose body never arrives
- still returns the posts when only the carousel feed hangs

**`frontend/src/app/(public)/(marketing)/marketing-latest-posts.test.tsx`**

- does not list a public carousel whose blog post is a draft
- leaves the section out when the public blog feed is unavailable
- lists only the published post and links it to the public blog post
- renders the English copy and the post's own cover
- shows the untitled label for a post without a usable title

**`frontend/src/app/(public)/(marketing)/marketing-mobile-fit.test.tsx`**

- lets the social links wrap

**`frontend/src/app/(public)/(marketing)/privacy-policy.test.tsx`**

- names the scheduler and the booking data

**`frontend/src/app/dashboard/create/[id]/layout.test.tsx`**

- checks the carousel before rendering the workspace

**`frontend/src/app/dashboard/create/[id]/publish/page.test.tsx`**

- cache-busts after a rebuild or a republish
- does not refresh after a failed Instagram publish
- falls back to a generic message on an unreadable failure
- gives the cover picker suggestions for the carousel topic
- gives the suggestions the carousel palette
- hides the workflow-bound sections without workflow state
- links the public carousel when there is no blog post
- offers no schedule before the final review
- offers only the Instagram publish while the final review waits
- offers the cover picker, slide edits and radar templates
- offers the schedule only with the Instagram publish
- publishes to the site and links the blog post
- refetches the project when only the workflow has the caption
- refreshes the workflow after publishing from the final review
- reports a thrown Instagram publish
- saves the panel texts at the workflow lock version
- says the artifacts are not ready yet
- shows a spinner while the project loads
- shows no published link after a failed site publish
- shows not-found without a project
- shows the failed notice instead of not-ready
- shows the server's reason when the site publish fails
- shows the title in the sticky-header breadcrumb and the heading
- shows the topic in the sticky-header breadcrumb and the heading when the title is blank
- uploads a cover panel photo to the library as a slide-1 photo
- waits for the workflow state before deciding (AE-0415 B25)

**`frontend/src/app/dashboard/create/workspace/create-run-progress-banner.test.tsx`**

- offers Check again past the stale threshold and fires the refetch

**`frontend/src/app/dashboard/dashboard-menu-button.test.tsx`**

- is labelled from the translations when closed and open

**`frontend/src/app/dashboard/layout-menu-button.test.tsx`**

- marks the menu button so the chat drawer can take it out of reach

**`frontend/src/app/layout.test.tsx`**

- is the dark one on the personal deployment
- is the homepage's on the personal deployment
- is the site's mark on the personal deployment

**`frontend/src/components/admin/user-table-responsive.test.tsx`**

- the helper refuses a low-contrast pair, so the check can fail

**`frontend/src/components/atoms/neon-badge.test.tsx`**

- Then border color should match variant text

**`frontend/src/components/layout/public-header.test.tsx`**

- does not render a Login link

**`frontend/src/constants/middleware.test.ts`**

- Then the privacy policy is public

**`frontend/src/constants/neon-contrast.test.ts`**

- is the same colour in the CSS theme

**`frontend/src/i18n/request.test.ts`**

- uses the visitor's locale without an explicit one

**`frontend/src/lib/company-routes.test.ts`**

- has a decision for every page of the app

**`frontend/src/modules/editorial-operations/board/workflow/components/neon-kanban-board.test.tsx`**

- renders the card badge with the semantic variant and pulse

**`frontend/src/modules/editorial/workspace/lib/cover-prompt-scenes.test.ts`**

- shares at most one value with any scene of the previous round

**`frontend/src/modules/slide-editor/lib/slide-editor-lib.test.ts`**

- tells what is done in it until it is let go

**`frontend/src/scripts/check-comments.test.ts`**

- passes on the real source tree

**`frontend/src/scripts/duplication-gate.test.ts`**

- Then the measured source duplication does not exceed the threshold

**`frontend/src/scripts/eslint-fetch-rule.test.ts`**

- ERRORS on fetch() inside useEffect within src/modules

**`frontend/src/scripts/eslint-no-else-return-rule.test.ts`**

- ERRORS on an else block after a returning if in production src

**`frontend/src/scripts/eslint-no-img-rule.test.ts`**

- ERRORS on a raw &lt;img> in production src

**`frontend/src/scripts/eslint-no-magic-numbers-rule.test.ts`**

- ERRORS on a bare magic number in production src

**`frontend/src/scripts/eslint-rule-overrides.test.ts`**

- PASSES on the same seeded duplicate once the rule is allow-listed

**`frontend/src/scripts/eslint-strict-presets.test.ts`**

- strict ESLint presets fire on seeded violations

**`frontend/src/scripts/eslint-strict-type-rules.test.ts`**

- ERRORS on an unnecessary ?? and on || over a nullable value
