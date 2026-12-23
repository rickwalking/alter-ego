"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { EDITORIAL_WORKFLOW_STATUS } from "@/constants/editorial-workflow";
import {
  resolveLocalizedSlides,
  useCarouselProject,
  useEditorialWorkflow,
} from "@/modules/editorial";
import {
  useCarouselPublicPostHref,
  usePublishInstagram,
  useRepublishCarousel,
  type LocalizedSlideReview,
} from "@/modules/publishing";
import { usePublicationAllowed } from "@/modules/business-profile";
import { authenticatedFetch } from "@/lib/authenticated-fetch";
import { canPublishInstagram } from "./publish-readiness";

export interface PublishResult {
  status: "idle" | "success" | "error";
  message?: string;
}

type CarouselProjectQuery = ReturnType<typeof useCarouselProject>;
type EditorialWorkflow = ReturnType<typeof useEditorialWorkflow>;

export type LoadedProject = NonNullable<CarouselProjectQuery["data"]>;

/** The project and workflow the publish page shows, and their refresh. */
export interface PublishPageData {
  projectId: string;
  projectQuery: CarouselProjectQuery;
  workflowState: EditorialWorkflow["state"];
  workflowLoaded: boolean;
  /** Refetch the workflow state and the project together. */
  refreshAll: () => Promise<unknown>;
  /** The rebuilt artifact version that cache-busts served URLs. */
  rebuiltVersion: string | null;
  handleRebuilt: (artifactVersion: string | null) => void;
  /** Republish after a repair, then cache-bust. */
  republishAfterRepair: () => void;
  /** Approved for publish: the site publish is offered. */
  canPublishToSite: boolean;
  /** Approved, or waiting at final review: Instagram "Publicar agora" is offered. */
  canPublishInstagram: boolean;
  /** The deployment's profile may publish; if not, the files are the end. */
  publicationAllowed: boolean;
  localizedSlides: LocalizedSlideReview[];
}

/** Republish the carousel, then cache-bust with the new artifact version. */
function useRepublishAfterRepair(
  projectId: string,
  onRebuilt: (artifactVersion: string | null) => void,
): () => void {
  const republish = useRepublishCarousel();
  return (): void => {
    republish.mutate(
      { projectId },
      { onSuccess: (data) => onRebuilt(data.artifact_version ?? null) },
    );
  };
}

/** The workflow wrote a caption the loaded project lacks: refetch it. */
function useRefetchForNewCaption(
  workflowCaption: string | null | undefined,
  projectCaption: string | null | undefined,
  refetchProject: () => Promise<unknown>,
): void {
  useEffect(() => {
    if (workflowCaption && !projectCaption) {
      void refetchProject();
    }
  }, [workflowCaption, projectCaption, refetchProject]);
}

/** What the workflow's state, and then the deployment's profile, let it publish. */
function publicationOffers(
  workflowState: EditorialWorkflow["state"],
  publicationAllowed: boolean,
): Pick<
  PublishPageData,
  "canPublishToSite" | "canPublishInstagram" | "publicationAllowed"
> {
  return {
    canPublishToSite:
      workflowState?.workflow_status ===
      EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH,
    canPublishInstagram:
      publicationAllowed && canPublishInstagram(workflowState),
    publicationAllowed,
  };
}

/**
 * The workflow state is not fetched on mount: the page refreshes it itself and
 * waits for it before deciding whether the artifacts exist.
 */
export function usePublishPageData(): PublishPageData {
  const publicationAllowed = usePublicationAllowed();
  const projectId = useParams<{ id: string }>().id;
  const projectQuery = useCarouselProject(projectId);
  const { refetch: refetchProject } = projectQuery;
  const { refreshState, state: workflowState } = useEditorialWorkflow(
    projectId,
    { initialFetch: false },
  );
  const [workflowLoaded, setWorkflowLoaded] = useState(false);
  const [rebuiltVersion, setRebuiltVersion] = useState<string | null>(null);

  const refreshAll = useCallback(
    (): Promise<unknown> => Promise.all([refreshState(), refetchProject()]),
    [refreshState, refetchProject],
  );

  const handleRebuilt = useCallback(
    (artifactVersion: string | null): void => {
      setRebuiltVersion(artifactVersion);
      void refreshAll();
    },
    [refreshAll],
  );

  useEffect(() => {
    void refreshState().then(() => setWorkflowLoaded(true));
  }, [refreshState]);

  useRefetchForNewCaption(
    workflowState?.caption,
    projectQuery.data?.caption,
    refetchProject,
  );

  const republishAfterRepair = useRepublishAfterRepair(
    projectId,
    handleRebuilt,
  );

  return {
    projectId,
    projectQuery,
    workflowState,
    workflowLoaded,
    refreshAll,
    rebuiltVersion,
    handleRebuilt,
    republishAfterRepair,
    ...publicationOffers(workflowState, publicationAllowed),
    localizedSlides: workflowState ? resolveLocalizedSlides(workflowState) : [],
  };
}

/** The error detail of a failed site publish (generic when unreadable). */
async function sitePublishError(
  response: Response,
  fallback: string,
): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    if (typeof body.detail === "string" && body.detail.length > 0) {
      return body.detail;
    }
  } catch {}
  return fallback;
}

/**
 * Publish the approved carousel to the public site. After a success,
 * `publishedHref` is the carousel's public blog post, else its public
 * carousel page; it is null before a publish and after a failure.
 */
export function usePublishToSite(
  projectId: string,
  refreshAll: () => Promise<unknown>,
): {
  sitePublishMessage: string | null;
  publishedHref: string | null;
  handlePublishToSite: () => void;
} {
  const blogPost = useCarouselPublicPostHref(projectId);
  const t = useTranslations("publish");
  const [sitePublishMessage, setSitePublishMessage] = useState<string | null>(
    null,
  );
  const [sitePublished, setSitePublished] = useState(false);
  const publish = async (): Promise<void> => {
    setSitePublishMessage(null);
    setSitePublished(false);
    try {
      const response = await authenticatedFetch(
        API_ENDPOINTS.CAROUSEL_PUBLISH(projectId),
        { method: HTTP_METHODS.POST },
      );
      if (!response.ok) {
        throw new Error(
          await sitePublishError(response, t("sitePublishFailed")),
        );
      }
      setSitePublishMessage(t("sitePublished"));
      setSitePublished(true);
      await Promise.all([refreshAll(), blogPost.refetch()]);
    } catch (error) {
      setSitePublishMessage(
        error instanceof Error ? error.message : t("sitePublishFailed"),
      );
    }
  };
  return {
    sitePublishMessage,
    publishedHref: sitePublished
      ? (blogPost.href ?? PUBLIC_ROUTE_PATHS.CAROUSEL_VIEWER(projectId))
      : null,
    handlePublishToSite: () => {
      void publish();
    },
  };
}

/**
 * Publish (or queue) the carousel on Instagram and report the outcome. A
 * publish from final review also approves it, so ``onPublished`` refreshes the
 * page's workflow state.
 */
export function useInstagramPublish(
  projectId: string,
  onPublished?: () => Promise<unknown>,
): {
  publishResult: PublishResult;
  isPublishing: boolean;
  handlePublishInstagram: (caption: string) => Promise<void>;
} {
  const t = useTranslations("publish");
  const publishInstagram = usePublishInstagram();
  const [publishResult, setPublishResult] = useState<PublishResult>({
    status: "idle",
  });
  const handlePublishInstagram = async (caption: string): Promise<void> => {
    try {
      const result = await publishInstagram.mutateAsync({ projectId, caption });
      if (result.status === "failed") {
        setPublishResult({
          status: "error",
          message: result.error_message ?? t("instagram.failed"),
        });
        return;
      }
      void onPublished?.();
      setPublishResult({
        status: "success",
        message:
          result.status === "published"
            ? t("instagram.published")
            : t("instagram.queued"),
      });
    } catch (error) {
      setPublishResult({
        status: "error",
        message: error instanceof Error ? error.message : t("instagram.failed"),
      });
    }
  };
  return {
    publishResult,
    isPublishing: publishInstagram.isPending,
    handlePublishInstagram,
  };
}
