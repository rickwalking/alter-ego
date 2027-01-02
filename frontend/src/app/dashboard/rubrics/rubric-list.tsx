"use client";

import { useTranslations } from "next-intl";
import { NEON_RED } from "@/constants/neon";
import { mapQualityRubricToPanelData } from "@/modules/editorial-operations";
import type { QualityRubric } from "@/modules/quality";
import { RubricPanel } from "./rubric-panel";
import { RubricsEmptyState } from "./rubrics-empty-state";
import { RubricsSkeleton } from "./rubrics-skeleton";
import { useOfCompany } from "./use-of-company";

/** One card. A company copies its studio's rubric and changes only its own. */
function RubricItem({
  rubric,
  onEdit,
  onCopy,
  onDelete,
}: Readonly<
  Pick<RubricListProps, "onEdit" | "onCopy" | "onDelete"> & {
    rubric: QualityRubric;
  }
>): React.ReactElement {
  const ofCompany = useOfCompany();
  const data = mapQualityRubricToPanelData(rubric);
  return (
    <RubricPanel
      rubric={ofCompany ? { ...data, contentTypes: [] } : data}
      onEdit={ofCompany && rubric.is_default ? undefined : () => onEdit(rubric)}
      onCopy={ofCompany ? () => onCopy(rubric) : undefined}
      onDelete={rubric.is_default ? undefined : () => onDelete(rubric)}
    />
  );
}

export interface RubricListProps {
  rubrics: QualityRubric[];
  loading: boolean;
  failed: boolean;
  onCreate: () => void;
  onEdit: (rubric: QualityRubric) => void;
  onCopy: (rubric: QualityRubric) => void;
  onDelete: (rubric: QualityRubric) => void;
}

/** The rubric cards, or what the page says without them. */
export function RubricList({
  rubrics,
  loading,
  failed,
  onCreate,
  ...actions
}: Readonly<RubricListProps>): React.ReactElement {
  const t = useTranslations("rubrics.page");
  if (loading) {
    return <RubricsSkeleton />;
  }
  if (failed) {
    return (
      <p role="alert" className="text-center py-8" style={{ color: NEON_RED }}>
        {t("loadError")}
      </p>
    );
  }
  if (rubrics.length === 0) {
    return <RubricsEmptyState onCreate={onCreate} />;
  }
  return (
    <>
      {rubrics.map((rubric) => (
        <RubricItem key={rubric.id} rubric={rubric} {...actions} />
      ))}
    </>
  );
}
