"use client";

import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { CREATE_STEPS } from "@/app/dashboard/create/constants";
import { LAYOUT_GRID_CLASS } from "./layout-grid";

const LOADING_KEY = "workspace";
const TEXT_LINES = 5;
const SUMMARY_ROWS = 5;
const TEAM_ROWS = 4;

/** The row of steps over the workspace. */
function StepsShape(): React.ReactElement {
  return (
    <div className="mb-7 flex overflow-hidden rounded-lg border border-[color:var(--color-neon-card-border)] bg-bg-card">
      <SkeletonRepeat count={CREATE_STEPS.length}>
        <div className="flex h-11 shrink-0 items-center gap-2 px-4 md:flex-1 md:shrink">
          <NeonSkeleton className="rounded-full" height={20} width={20} />
          <NeonSkeleton height={12} width={72} />
        </div>
      </SkeletonRepeat>
    </div>
  );
}

/** The step on the left, the summary and the team on the right. */
function BodyShape(): React.ReactElement {
  return (
    <div className={LAYOUT_GRID_CLASS}>
      <div className="flex flex-col gap-6">
        <NeonCard padding="md" className="flex flex-col gap-3">
          <SkeletonLine height={20} width="40%" />
          <SkeletonRepeat count={TEXT_LINES}>
            <SkeletonLine height={20} width="100%" />
          </SkeletonRepeat>
        </NeonCard>
        <NeonSkeleton className="rounded-lg" height={180} />
      </div>
      <div className="flex flex-col gap-4">
        <NeonCard padding="md" className="flex flex-col gap-3">
          <SkeletonLine height={20} width="50%" />
          <SkeletonRepeat count={SUMMARY_ROWS}>
            <div className="flex justify-between gap-3">
              <SkeletonLine height={24} width={72} />
              <SkeletonLine height={24} width={120} />
            </div>
          </SkeletonRepeat>
        </NeonCard>
        <NeonCard padding="md" className="flex flex-col gap-4">
          <SkeletonLine height={20} width="60%" />
          <SkeletonRepeat count={TEAM_ROWS}>
            <div className="flex items-center gap-3">
              <NeonSkeleton className="rounded-full" height={40} width={40} />
              <SkeletonLine height={20} width="50%" className="flex-1" />
            </div>
          </SkeletonRepeat>
        </NeonCard>
      </div>
    </div>
  );
}

/** Below the steps, while the page moves to the step the work is on. */
export function WorkspaceBodySkeleton(): React.ReactElement {
  return (
    <LoadingRegion what={LOADING_KEY}>
      <BodyShape />
    </LoadingRegion>
  );
}

/** The whole carousel workspace, before the carousel is known. */
export function WorkspacePageSkeleton(): React.ReactElement {
  const t = useTranslations("create.topBar");
  return (
    <StudioPageLoading
      title={t("title")}
      breadcrumb={t("projects")}
      className="p-7"
    >
      <LoadingRegion what={LOADING_KEY}>
        <StepsShape />
        <BodyShape />
      </LoadingRegion>
    </StudioPageLoading>
  );
}
