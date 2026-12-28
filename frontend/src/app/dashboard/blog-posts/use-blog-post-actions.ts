"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import {
  BLOG_POST_ERR_CAROUSEL_DELETE_BLOCKED,
  BlogPostMutationError,
} from "@/modules/publishing";
import { BLOG_POSTS_I18N_NAMESPACE } from "@/modules/editorial-operations";
import { useSingleFlight } from "@/lib/use-single-flight";
import type { DashboardBlogPost } from "@/modules/editorial-operations";
import type { BlogPostActionHandlers } from "@/app/dashboard/blog-posts/types";

interface UseBlogPostActionsInput {
  deletePost: (id: string, lockVersion: number) => Promise<boolean>;
  unpublish: (id: string, lockVersion: number) => Promise<unknown>;
}

interface UseBlogPostActionsResult {
  actions: BlogPostActionHandlers;
  deleteTarget: DashboardBlogPost | null;
  deleting: boolean;
  actionError: string | null;
  confirmDelete: () => Promise<void>;
  cancelDelete: () => void;
}

/** The text that tells why an action did not work. */
function errorKey(err: unknown): string {
  if (!(err instanceof BlogPostMutationError)) {
    return "errors.actionFailed";
  }
  return err.code === BLOG_POST_ERR_CAROUSEL_DELETE_BLOCKED
    ? "errors.carouselDeleteBlocked"
    : "errors.versionConflict";
}

/**
 * Page-level state machine for the card management actions:
 * delete goes through an explicit confirmation dialog; hide (unpublish)
 * fires directly; guard failures surface as localized error copy.
 */
export function useBlogPostActions({
  deletePost,
  unpublish,
}: UseBlogPostActionsInput): UseBlogPostActionsResult {
  const t = useTranslations(BLOG_POSTS_I18N_NAMESPACE);
  const [deleteTarget, setDeleteTarget] = useState<DashboardBlogPost | null>(
    null,
  );
  const removal = useSingleFlight();
  const hiding = useSingleFlight();
  const [actionError, setActionError] = useState<string | null>(null);

  const mapError = (err: unknown): string => t(errorKey(err));

  const removePost = async (post: DashboardBlogPost): Promise<void> => {
    setActionError(null);
    try {
      await deletePost(post.id, post.lockVersion);
    } catch (err) {
      setActionError(mapError(err));
    } finally {
      setDeleteTarget(null);
    }
  };

  const confirmDelete = async (): Promise<void> => {
    if (deleteTarget) {
      await removal.run(deleteTarget.id, () => removePost(deleteTarget));
    }
  };

  const hidePost = async (post: DashboardBlogPost): Promise<void> => {
    setActionError(null);
    try {
      await unpublish(post.id, post.lockVersion);
    } catch (err) {
      setActionError(mapError(err));
    }
  };

  return {
    actions: {
      onDelete: (post: DashboardBlogPost) => setDeleteTarget(post),
      onHide: (post: DashboardBlogPost) =>
        void hiding.run(post.id, () => hidePost(post)),
      hidingId: hiding.pending,
    },
    deleteTarget,
    deleting: removal.pending !== null,
    actionError,
    confirmDelete,
    cancelDelete: () => setDeleteTarget(null),
  };
}
