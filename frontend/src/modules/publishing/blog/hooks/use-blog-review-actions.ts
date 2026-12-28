"use client";

/**
 * Review, publish and schedule controls of the blog editor.
 *
 * They call the existing `blog_post_workflow` routes through the status
 * guards (a draft cannot jump to `published`: the 400 is shown, not
 * swallowed). The author may review their own post, so "Publish
 * now" on a draft runs submit-review (the author as reviewer) -> approve ->
 * publish in one flow. A failed action's error is shown in the review bar
 * (with its code-specific copy), next to the control that failed.
 */

import { useRef, useState } from "react";

import {
  BLOG_EDITOR_ERROR_KINDS,
  BLOG_REVIEW_ACTIONS,
  type BlogReviewAction,
} from "@/constants/blog-editor";
import {
  approvePost,
  BlogEditorRequestError,
  cancelSchedule,
  publishPost,
  rejectPost,
  schedulePost,
  submitForReview,
  unpublishPost,
} from "../blog-editor-requests";
import type { BlogPost } from "../types";
import type { BlogEditorError } from "./types";
import { locked } from "./use-blog-post-editor";
import type {
  BlogReviewActions,
  ReviewRun,
  ReviewTask,
  UseBlogPostEditorResult,
} from "./types";

async function publishNowFlow(post: BlogPost): Promise<BlogPost> {
  const submitted = await submitForReview(post.id, null);
  const approved = await approvePost(submitted.id);
  return publishPost(locked(approved));
}

/** One action at a time; the answer replaces the post on the screen. */
function useReviewRun(editor: UseBlogPostEditorResult): ReviewRun {
  const [running, setRunning] = useState<BlogReviewAction | null>(null);
  const isRunning = useRef(false);
  const [error, setError] = useState<BlogEditorError | null>(null);

  const run = async (
    action: BlogReviewAction,
    task: ReviewTask,
  ): Promise<void> => {
    const post = editor.post;
    if (!post || editor.dirty || isRunning.current) {
      return;
    }
    isRunning.current = true;
    setRunning(action);
    setError(null);
    try {
      editor.replaceFromServer(await task(post));
    } catch (err) {
      await editor.reload();
      setError(
        err instanceof BlogEditorRequestError
          ? { kind: err.kind, detail: err.detail }
          : { kind: BLOG_EDITOR_ERROR_KINDS.FAILED, detail: null },
      );
    } finally {
      isRunning.current = false;
      setRunning(null);
    }
  };

  return { running, error, run };
}

export function useBlogReviewActions(
  editor: UseBlogPostEditorResult,
): BlogReviewActions {
  const { running, error, run } = useReviewRun(editor);
  return {
    pending: running !== null,
    running,
    error,
    submitForReview: (reviewerId) =>
      run(BLOG_REVIEW_ACTIONS.SUBMIT, (post) =>
        submitForReview(post.id, reviewerId),
      ),
    approve: () =>
      run(BLOG_REVIEW_ACTIONS.APPROVE, (post) => approvePost(post.id)),
    reject: (reason) =>
      run(BLOG_REVIEW_ACTIONS.REJECT, (post) => rejectPost(post.id, reason)),
    publish: () =>
      run(BLOG_REVIEW_ACTIONS.PUBLISH, (post) => publishPost(locked(post))),
    publishNow: () => run(BLOG_REVIEW_ACTIONS.PUBLISH_NOW, publishNowFlow),
    unpublish: () =>
      run(BLOG_REVIEW_ACTIONS.UNPUBLISH, (post) => unpublishPost(locked(post))),
    schedule: (iso) =>
      run(BLOG_REVIEW_ACTIONS.SCHEDULE, (post) =>
        schedulePost(locked(post), iso),
      ),
    cancelSchedule: () =>
      run(BLOG_REVIEW_ACTIONS.CANCEL_SCHEDULE, (post) =>
        cancelSchedule(locked(post)),
      ),
  };
}
