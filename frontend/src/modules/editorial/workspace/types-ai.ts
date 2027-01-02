import type { EditorialRunStage } from "@/constants/editorial-workflow";
/** Types for blog AI assistance. */

import type { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";

export interface BlogAiSuggestResult {
  original_text: string;
  suggested_text: string;
  suggestion_type: string;
  explanation: string;
}

export interface BlogAiImproveResult {
  original_text: string;
  improved_text: string;
  action: string;
}

export interface VoiceScoreResult {
  tone_match: number;
  sentence_structure_match: number;
  opinion_strength: number;
  originality: number;
  human_authenticity: number;
  overall: number;
  suggestions: string[];
  passed: boolean;
}

export interface RubricEvaluationResult {
  rubric_id: string;
  overall_score: number;
  passed: boolean;
  scores: Record<string, { score: number; weight: number; passed: boolean }>;
  feedback: Record<string, unknown>[];
}

export interface ContentSource {
  id: string;
  project_id?: string | null;
  title: string;
  content: string;
  source_type: string;
  extracted_key_points: string[];
  tags: string[];
  is_primary: boolean;
}

/** Severity tier for a validation violation. */
export type ViolationSeverity = "blocker" | "warning";

export interface SlideValidationViolation {
  code: string;
  message: string;
  slide_index?: number | null;
  locale?: string | null;
  field?: string | null;
  /** Absent defaults to a blocking treatment client-side. */
  severity?: ViolationSeverity | null;
  /** Structured-item address (slide-edit ``field_violations`` only). */
  item_list?: string | null;
  item_index?: number | null;
  item_field?: string | null;
}

export interface SlideValidationReport {
  validation_status: string;
  validated_at: string;
  blocking: boolean;
  violations: SlideValidationViolation[];
}

/** What the reviewer found on the finished carousel. */
export interface FinalReview {
  points: SlideValidationViolation[];
  /** The checks that could not run: without any, no points means no faults. */
  not_checked: string[];
}

export interface LocalizedSlideReview {
  slide_index: number;
  slide_type: string;
  presentation_pt: Record<string, unknown>;
  presentation_en: Record<string, unknown>;
  /**
   * The slide shows each structured item as one checklist line (the item
   * title), so the editor edits only that line. Set from the workflow state's
   * ``checklist_slide_indexes``; the backend ignores it on edits.
   */
  checklist?: boolean;
}

/** What the template writes on a slide that its reviewed copy does not say. */
export interface DrawnSlide {
  slide_index: number;
  /** The company's closing sentence; empty on every other slide. */
  sentence_pt: string;
  sentence_en: string;
  /** The source in the footer; empty when the slide names none. */
  source: string;
  /** The handwritten labels in the drawing. */
  labels_pt?: string[];
  labels_en?: string[];
}

export interface SlideImagePrompt {
  slide_index: number;
  title: string;
  image_prompt: string;
  rendered_image_prompt?: string | null;
  image_generation_key?: string | null;
  image_prompt_hash?: string | null;
  image_provider?: string | null;
  image_model?: string | null;
  image_style?: string | null;
  theme_name?: string | null;
  theme_colors?: Record<string, string> | null;
}

/** Derived from ``WORKFLOW_PHASE_STATUS`` so the literals stay in sync with the source of truth. */
export type WorkflowPhaseStatus =
  (typeof WORKFLOW_PHASE_STATUS)[keyof typeof WORKFLOW_PHASE_STATUS];

/** One thing being done in a run, told by the step that does it. */
export interface RunWork {
  act: string;
  done?: number | null;
  total?: number | null;
  /** Sources that were not kept. */
  dropped?: number | null;
  site?: string | null;
  slides?: number[];
}

/** What the agent of a step did with the newest feedback. */
export interface RoundAnswer {
  outcome: "changed" | "partly" | "unchanged" | "question" | "off_topic";
  /** Their own words; may be empty. */
  said: string;
  /** Slides that changed. */
  slides: number[];
  /** Slides the person named and that did not change. */
  stayed?: number[];
  /** Numbers the person named that no slide has. */
  unknown?: number[];
  /** Sources that are new. */
  added: number;
  /** Sources that were taken out. */
  removed: number;
}

export interface EditorialWorkflowState {
  project_id: string;
  current_phase: string;
  phase_status: WorkflowPhaseStatus;
  research_findings: Record<string, unknown>[];
  outline: Record<string, unknown>[];
  slide_drafts: Record<string, unknown>[];
  slide_image_prompts?: SlideImagePrompt[] | null;
  image_assets?: string[];
  design_applied?: boolean;
  phase_progress?: Record<string, unknown> | null;
  rubric_scores?: Record<string, unknown>;
  caption?: string;
  blog_markdown?: string;
  linkedin_post_pt?: string;
  linkedin_post_en?: string;
  status: string;
  workflow_status?: string;
  persona_scores?: Record<string, unknown>;
  lock_version?: number;
  error_message?: string;
  presentation_policy_version?: string | null;
  localized_slides?: LocalizedSlideReview[];
  /** The newest answer per step; absent when there is none. */
  round_answers?: Record<string, RoundAnswer>;
  /** Slides whose structured items render as one checklist line each. */
  checklist_slide_indexes?: number[];
  /** Only on a company's carousel. */
  drawn_slides?: DrawnSlide[];
  /** False when the template draws every picture itself: no image is stored. */
  takes_artwork?: boolean;
  presentation_validation?: SlideValidationReport | null;
  /**
   * Fail-closed content-gate report mirrored from the content
   * interrupt payload; present only when the content build's
   * validate -> repair -> retry chain still ended blocking.
   */
  content_gate_validation?: SlideValidationReport | null;
  /**
   * Only while the finished carousel waits for its approval, and only in the
   * whole state: the live events do not carry it.
   */
  final_review?: FinalReview | null;
  /**
   * Recovery-hint code set while the design step holds a blocking
   * validation report — direct edits or a content send-back resolve the
   * violations; a plain revise alone does not modify content.
   */
  design_recovery_hint?: string | null;
  /**
   * Run metadata present ONLY while phase_status === in_progress —
   * ISO start timestamp + coarse stage; the create-flow banner reconstructs
   * from these on reload (no dependency on the run.started SSE event).
   */
  run_started_at?: string | null;
  run_stage?: EditorialRunStage | (string & {}) | null;
  /** The step the run makes; null when it is not known. */
  run_phase?: string | null;
  /** What is being done now, with only the facts that are known. */
  run_work?: RunWork | null;
  /** While the step waits for its turn: how many carousels run before it. */
  waiting_ahead?: number | null;
}
