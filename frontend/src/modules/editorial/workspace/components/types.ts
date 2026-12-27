/**
 * Editorial workspace component prop types (colocated `types.ts`).
 *
 * Per the component-type-location convention (
 * `frontend/scripts/component-type-location.config.mjs`), component prop shapes
 * live here rather than inline in the `.tsx` files.
 */

import type { SlideImagePrompt } from "@/modules/editorial/workspace/types-ai";
import type { CoverIdeaSource } from "@/constants/cover-prompt-ideas";
import type { CoverIdeasPalette } from "@/schemas/cover-prompt-ideas";
import type { RepairSlideDiff } from "@/modules/editorial/workspace/hooks/use-repair-carousel";

export interface ImagePromptReviewProps {
  prompts: SlideImagePrompt[] | null | undefined;
  readOnly?: boolean;
}

export interface PhaseFailedProps {
  currentPhase: string;
}

export interface PicturesFailedProps {
  slides: number[];
  /** Whether a new try is offered below. */
  canTryAgain: boolean;
}

export interface ErrorDetailProps {
  message: string;
}

export interface FailureTitleProps {
  /** How many pictures were not made. */
  pictures: number;
}

export interface StartOverProps {
  label?: string;
  isPrimary: boolean;
  isRunning: boolean;
  disabled?: boolean;
  onStart: () => void;
}

export interface WorkflowFailedCardProps {
  currentPhase: string;
  errorMessage: string | null | undefined;
  onRetry: () => void;
  isRetrying: boolean;
  /** The phase Retry, shown before the restart button. */
  recoveryAction?: React.ReactNode;
  /** Names the restart and makes it the secondary action. */
  restartLabel?: string;
  restartDisabled?: boolean;
  /** Not known yet whether there is another way than starting over. */
  checkingRecovery?: boolean;
  /** The slides whose picture was not made; the others keep theirs. */
  slidesWithoutPicture?: number[];
}

export interface AutoRepairButtonProps {
  projectId: string;
  /** Refresh workflow state/slides after a repair (and on a run-in-progress 409). */
  onRepaired?: () => void;
  /**
   * Completed carousels chain a republish so the served PDF reflects the fix.
   * The publish page (which owns the publishing context) supplies this — the
   * button stays free of a cross-context import into publishing.
   */
  onRepublishNeeded?: () => void;
}

/** The slide-1 hook picker at the outline gate. */
export interface HookPickerProps {
  projectId: string;
  /** Up to five candidates generated from the owner's thesis. */
  candidates: readonly string[];
  /** The hook currently on slide 1 (the saved pick, else candidate 1). */
  initialHook: string;
  /** False when no thesis word shows up on slides 1-2 (outline check). */
  thesisEarly?: boolean;
}

/** What one auto-repair fixed and how many blockers it left. */
export interface RepairOutcome {
  fixed: RepairSlideDiff[];
  remaining: number;
}

/** The suggestion list of a cover-photo prompt field. */
export interface CoverPromptIdeasProps {
  ideas: readonly string[];
  source: CoverIdeaSource;
  onPick: (idea: string) => void;
  onMore: () => void;
  onShuffle: () => void;
  canAskMore: boolean;
  loadingMore: boolean;
  moreFailed: boolean;
}

/** A cover-photo prompt field with its curated and AI suggestions. */
export interface CoverPromptFieldProps {
  id: string;
  topic: string;
  palette: CoverIdeasPalette | null;
  value: string;
  /** What the text is for; defaults to shooting or making a photo. */
  hint?: string;
  onChange: (value: string) => void;
}

/** The suggestions of a cover prompt: the carousel topic and palette, and what a tap fills. */
export interface CoverPromptSuggestionsProps {
  topic: string;
  palette: CoverIdeasPalette | null;
  /** Keeps the curated set stable per carousel (its id); defaults to the topic. */
  seed?: string;
  onPick: (prompt: string) => void;
}

/** The copy button of the cover-photo prompt. */
export interface CoverPromptCopyProps {
  text: string;
}

/** AI ideas of the cover-photo prompt and the topic/palette key they answer. */
export interface CoverAiIdeas {
  context: string;
  ideas: readonly string[];
}
