"use client";

import { useTranslations } from "next-intl";
import {
  NeonAlert,
  NeonAlertDescription,
} from "@/components/molecules/neon-alert";

import { NeonButton } from "@/components/atoms/neon-button";
import {
  NeonCard,
  NeonCardContent,
  NeonCardHeader,
  NeonCardTitle,
} from "@/components/molecules/neon-card";

import type { ContentSource } from "@/modules/publishing";

interface CreateSourceMaterialsProps {
  projectId: string;
  onSourcesChange?: (sources: ContentSource[]) => void;
}

import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  RefreshArea,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { AddSourceForm, SourceItem } from "./create-source-parts";
import {
  useProjectSources,
  useSourceForm,
  type ProjectSources,
} from "./use-project-sources";

const ROW_HEIGHT = 118;
const ROW_COUNT = 2;

/** The sources, or their shapes before the first answer. */
function SourceRows({
  list,
}: Readonly<{ list: ProjectSources }>): React.JSX.Element | null {
  const t = useTranslations("editorialWorkflow");
  if (list.loading) {
    return (
      <LoadingRegion what="sources" className="flex flex-col gap-4">
        <SkeletonRepeat count={ROW_COUNT}>
          <NeonSkeleton className="rounded-md" height={ROW_HEIGHT} />
        </SkeletonRepeat>
      </LoadingRegion>
    );
  }
  if (list.sources.length === 0) {
    return list.error ? null : (
      <p className="text-sm text-muted-foreground">{t("noSources")}</p>
    );
  }
  return (
    <RefreshArea refreshing={list.refreshing} className="space-y-4">
      {list.sources.map((source) => (
        <SourceItem
          key={source.id}
          source={source}
          extracting={list.extracting}
          onExtract={list.extractKeyPoints}
        />
      ))}
    </RefreshArea>
  );
}

export function CreateSourceMaterials({
  projectId,
  onSourcesChange,
}: Readonly<CreateSourceMaterialsProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  const list = useProjectSources(projectId, onSourcesChange);
  const form = useSourceForm(projectId, list);
  const { error } = list;

  return (
    <NeonCard>
      <NeonCardHeader className="flex flex-row items-center justify-between">
        <NeonCardTitle>{t("sourcesTitle")}</NeonCardTitle>
        <NeonButton
          size="sm"
          variant="outline"
          loading={list.loading || list.refreshing}
          onClick={() => void list.loadSources()}
        >
          {t("actions.refresh")}
        </NeonButton>
      </NeonCardHeader>
      <NeonCardContent className="max-h-[520px] space-y-4 overflow-y-auto">
        <AddSourceForm form={form} />

        {error && (
          <NeonAlert variant="destructive">
            <NeonAlertDescription>{error}</NeonAlertDescription>
          </NeonAlert>
        )}
        <SourceRows list={list} />
      </NeonCardContent>
    </NeonCard>
  );
}
