"use client";

import { useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { usePersonalDeployment } from "@/components/providers";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { EDITORIAL_WORKFLOW_TRANSPORT_MODE } from "@/constants/editorial-workflow";
import { STILL_WHEN_ASKED } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";
import {
  ReviewTexts,
  SlideStage,
  TextButton,
  UnsavedTextsGuard,
} from "@/modules/publishing";
import { resolveBlogMarkdown } from "@/app/dashboard/create/workspace/create-phase-review-helpers";
import { WorkflowLiveUpdatesDisconnected } from "@/app/dashboard/create/workspace/workflow-live-updates-disconnected";
import { BlogTab } from "./blog-tab";
import { ReviewCoverPicker } from "./cover-picker";
import { offersCoverPicker } from "./readiness";
import { markedSlides } from "./review-points";
import { ReviewSide } from "./review-side";
import { ReviewSkeleton } from "./review-skeleton";
import {
  useReviewPage,
  type ReviewPageData,
  type ReviewPageInput,
} from "./use-review-page";

interface ReviewPageProps extends ReviewPageInput {
  failedCard: React.ReactNode;
}

interface PageProps {
  page: ReviewPageData;
}

/** Another cover, where the carousel offers it. */
function CoverChange({ page }: Readonly<PageProps>): React.JSX.Element | null {
  const t = useTranslations("reviewPage.cover");
  const [open, setOpen] = useState(false);
  if (!page.workflow.state || !offersCoverPicker(page.project)) {
    return null;
  }
  return (
    <div className="mt-3.5 space-y-3.5">
      <TextButton onClick={() => setOpen((shown) => !shown)}>
        {t(open ? "close" : "change")}
      </TextButton>
      {open ? (
        <ReviewCoverPicker project={page.project} onSwitched={page.onRebuilt} />
      ) : null}
    </div>
  );
}

function Stage({ page }: Readonly<PageProps>): React.JSX.Element {
  const { project, files, workflow, points } = page;
  return (
    <SlideStage
      slides={files.slides}
      title={files.title}
      language={page.language}
      onLanguage={page.setLanguage}
      selected={page.selected}
      onSelect={page.setSelected}
      marked={markedSlides(points)}
      updating={page.updating}
      editorHref={
        workflow.state ? DASHBOARD_ROUTES.CREATE_EDITOR(project.id) : null
      }
    >
      <CoverChange page={page} />
    </SlideStage>
  );
}

function Texts({ page }: Readonly<PageProps>): React.JSX.Element {
  const { project, texts, workflow } = page;
  const personal = usePersonalDeployment();
  const { state } = workflow;
  return (
    <ReviewTexts
      editor={texts.editor}
      history={texts.history}
      language={page.language}
      hasLinkedIn={personal}
      blog={
        personal && state ? (
          <BlogTab
            projectId={project.id}
            fallbackMarkdown={resolveBlogMarkdown(state)}
            copyUnsaved={texts.unsaved}
          />
        ) : undefined
      }
    />
  );
}

/** The last step: the slides large, the decision beside them, the texts below. */
export function ReviewPage({
  failedCard,
  ...input
}: Readonly<ReviewPageProps>): React.JSX.Element {
  const page = useReviewPage(input);
  const stage = useRef<HTMLDivElement>(null);
  const { workflow, texts, setSelected } = page;
  if (!page.known) {
    return <ReviewSkeleton />;
  }
  return (
    <div className={cn("mx-auto max-w-[1360px] space-y-9", STILL_WHEN_ASKED)}>
      {workflow.transportMode ===
      EDITORIAL_WORKFLOW_TRANSPORT_MODE.DISCONNECTED ? (
        <WorkflowLiveUpdatesDisconnected
          onRetry={workflow.reconnectLiveUpdates}
        />
      ) : null}
      <div className="grid grid-cols-1 gap-9 lg:grid-cols-[minmax(0,1fr)_400px]">
        <div ref={stage} className="min-w-0 scroll-mt-20">
          <Stage page={page} />
        </div>
        <ReviewSide
          page={page}
          failedCard={failedCard}
          onSeeSlide={(number) => {
            setSelected(number);
            stage.current?.scrollIntoView({ block: "nearest" });
          }}
        />
      </div>
      <Texts page={page} />
      <UnsavedTextsGuard dirty={texts.unsaved} />
    </div>
  );
}
