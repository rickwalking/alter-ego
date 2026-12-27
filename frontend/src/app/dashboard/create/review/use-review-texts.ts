"use client";

import {
  COPY_FIELDS,
  mergePublishProjectWithWorkflow,
  useCopyEditor,
  useCopyHistory,
  useCopySave,
  type CopyEditor,
  type CopyHistory,
  type EditorialWorkflowState,
} from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";

/** The caption and LinkedIn posts of the page. */
export interface ReviewTextsState {
  editor: CopyEditor;
  history: CopyHistory;
  /** There are edits that are not saved. */
  unsaved: boolean;
  /** Something is not saved yet, or a save or a restore is running. */
  waiting: boolean;
}

/**
 * The saved texts of the carousel, and those of the workflow only where it has none.
 * A save sends the workflow's lock version and reads the carousel again, so the
 * approval that follows sends the new one.
 */
export function useReviewTexts(
  project: CarouselProjectResponse,
  state: EditorialWorkflowState | null,
  refreshAll: () => Promise<unknown>,
): ReviewTextsState {
  const lockVersion = state?.lock_version;
  const save = useCopySave(project.id, lockVersion, refreshAll);
  const history = useCopyHistory(project.id, lockVersion, refreshAll);
  const editor = useCopyEditor(
    mergePublishProjectWithWorkflow(project, state),
    save,
  );
  const unsaved = editor.canSave && editor.isDirty(COPY_FIELDS);
  return {
    editor,
    history,
    unsaved,
    waiting:
      unsaved ||
      editor.status.kind === "saving" ||
      history.status.kind === "restoring",
  };
}
