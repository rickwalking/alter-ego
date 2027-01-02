"use client";

import { useCallback, useEffect, useState } from "react";
import { usePersonalDeployment } from "@/components/providers";
import { resolveLocalizedSlides } from "@/modules/editorial";
import {
  carouselFiles,
  useSlidesMadeAgain,
  type CarouselFiles,
  type EditorialWorkflowState,
  type ViewerLanguage,
} from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import type { CreateWorkflowApi } from "@/app/dashboard/create/workspace/create-workflow-panel-state";
import {
  areFilesUnderWay,
  slidesBeingMade,
  waitingFiles,
  type WaitingFiles,
} from "./readiness";
import { reviewPoints, type ReviewPoint } from "./review-points";
import { useReviewTexts, type ReviewTextsState } from "./use-review-texts";

const FILES_ASKED_MS = 5000;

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
  /** What stands in for files that are not there; null when they are. */
  waitingFiles: WaitingFiles | null;
  files: CarouselFiles;
  /** The first slide in Portuguese, which is what Instagram gets. */
  cover: string | null;
  language: ViewerLanguage;
  setLanguage: (language: ViewerLanguage) => void;
  selected: number;
  setSelected: (number: number) => void;
  points: readonly ReviewPoint[];
  /** The slides that are being made again right now. */
  updating: ReadonlySet<number>;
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

/** Files under way are asked for until they are there. */
function useFilesUnderWay(
  waits: boolean,
  refetchProject: () => Promise<unknown>,
): void {
  useEffect(() => {
    if (!waits) {
      return undefined;
    }
    const asking = setInterval(() => void refetchProject(), FILES_ASKED_MS);
    return () => clearInterval(asking);
  }, [waits, refetchProject]);
}

/** The address of the first slide Instagram gets. */
function instagramCover(
  made: Omit<Parameters<typeof carouselFiles>[0], "language">,
): string | null {
  return carouselFiles({ ...made, language: "pt" }).slides[0]?.url ?? null;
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
  const waiting = waitingFiles(project, state);
  useFilesUnderWay(waiting === "making" || waiting === "owed", refetchProject);
  const texts = useReviewTexts(project, state, refreshAll);
  const slides = state ? resolveLocalizedSlides(state) : [];
  const again = useSlidesMadeAgain(project.id);
  const slideNumbers = slides.map((slide) => slide.slide_index);
  const made = { project, slideNumbers, version };
  const files = carouselFiles({ ...made, language });
  return {
    project,
    workflow,
    known,
    waitingFiles: waiting,
    files,
    cover: instagramCover(made),
    updating: slidesBeingMade(
      files.slides.map((slide) => slide.number),
      { ...again, all: again.all || areFilesUnderWay(project, state) },
    ),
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
