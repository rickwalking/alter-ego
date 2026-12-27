"use client";

import { useCallback, useEffect, useState } from "react";
import { usePersonalDeployment } from "@/components/providers";
import { resolveLocalizedSlides } from "@/modules/editorial";
import {
  carouselFiles,
  type CarouselFiles,
  type EditorialWorkflowState,
  type ViewerLanguage,
} from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import type { CreateWorkflowApi } from "@/app/dashboard/create/workspace/create-workflow-panel-state";
import { reviewPoints, type ReviewPoint } from "./review-points";
import { useReviewTexts, type ReviewTextsState } from "./use-review-texts";

/** What the page is made from. */
export interface ReviewPageInput {
  project: CarouselProjectResponse;
  workflow: CreateWorkflowApi;
  refetchProject: () => Promise<unknown>;
}

/** Everything the review and publish page shows. */
export interface ReviewPageData {
  project: CarouselProjectResponse;
  workflow: CreateWorkflowApi;
  /** Whether it is known by now if the carousel has a workflow. */
  known: boolean;
  files: CarouselFiles;
  language: ViewerLanguage;
  setLanguage: (language: ViewerLanguage) => void;
  selected: number;
  setSelected: (number: number) => void;
  points: readonly ReviewPoint[];
  texts: ReviewTextsState;
  refreshAll: () => Promise<unknown>;
  /** The files were made again as this version. */
  onRebuilt: (artifactVersion: string | null) => void;
}

/** A carousel of the old pipeline has no workflow: ask once before deciding so. */
function useWorkflowKnown(
  state: EditorialWorkflowState | null,
  refreshState: () => Promise<unknown>,
): boolean {
  const [asked, setAsked] = useState(false);
  const missing = state === null;
  useEffect(() => {
    if (missing) {
      void refreshState().then(() => setAsked(true));
    }
  }, [missing, refreshState]);
  return !missing || asked;
}

/** The workflow wrote a caption that the loaded carousel does not have yet. */
function useNewCaption(
  waits: boolean,
  refetchProject: () => Promise<unknown>,
): void {
  useEffect(() => {
    if (waits) {
      void refetchProject();
    }
  }, [waits, refetchProject]);
}

export function useReviewPage({
  project,
  workflow,
  refetchProject,
}: ReviewPageInput): ReviewPageData {
  const { state, refreshState } = workflow;
  const personal = usePersonalDeployment();
  const [language, setLanguage] = useState<ViewerLanguage>("pt");
  const [selected, setSelected] = useState(1);
  const [version, setVersion] = useState<string | null>(null);
  const known = useWorkflowKnown(state, refreshState);
  const refreshAll = useCallback(
    () => Promise.all([refreshState(), refetchProject()]),
    [refreshState, refetchProject],
  );
  useNewCaption(Boolean(state?.caption && !project.caption), refetchProject);
  const texts = useReviewTexts(project, state, refreshAll);
  const slides = state ? resolveLocalizedSlides(state) : [];
  return {
    project,
    workflow,
    known,
    files: carouselFiles({
      project,
      language,
      slideNumbers: slides.map((slide) => slide.slide_index),
      version,
    }),
    language,
    setLanguage,
    selected,
    setSelected,
    points: state ? reviewPoints(state, !personal) : [],
    texts,
    refreshAll,
    onRebuilt: (artifactVersion) => {
      setVersion(artifactVersion);
      void refreshAll();
    },
  };
}
