"use client";

import { useTranslations } from "next-intl";
import { usePersonalDeployment } from "@/components/providers";
import { NeonButton } from "@/components/atoms/neon-button";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { asString } from "../create-phase-review-helpers";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { RoundAnswerLine } from "../round-answer-line";
import { FindingReference } from "./finding-reference";
import { UnreadLink } from "./unread-link";

/** A company's source is a whole law: past this many points the list is folded. */
const OPEN_POINTS = 5;

function FindingPoints({
  points,
}: Readonly<{ points: readonly string[] }>): React.ReactElement | null {
  const t = useTranslations("editorialWorkflow.review");
  const personal = usePersonalDeployment();
  if (points.length === 0) {
    return null;
  }
  const list = (
    <ul className="list-disc space-y-0.5 pl-4 text-[var(--color-text-muted)]">
      {points.map((point) => (
        <li key={point}>{point}</li>
      ))}
    </ul>
  );
  if (personal || points.length <= OPEN_POINTS) {
    return list;
  }
  return (
    <details>
      <summary className="cursor-pointer text-[var(--color-text-muted)]">
        {t("findingPoints", { count: points.length })}
      </summary>
      {list}
    </details>
  );
}

export interface ResearchPhaseReviewProps {
  state: EditorialWorkflowState;
  /** Take out the source at this place, counted from 1. */
  onRemoveSource?: (position: number) => void;
  /** Send the text of the link at this place, which the app could not read. */
  onPasteText?: (position: number, text: string) => void;
}

interface FindingProps {
  finding: Record<string, unknown>;
  position: number;
  onRemove?: (position: number) => void;
  onPaste?: (position: number, text: string) => void;
}

/** One source with its points; the studio's own sources cannot be taken out. */
function Finding({
  finding,
  position,
  onRemove,
  onPaste,
}: Readonly<FindingProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow.review");
  const source =
    asString(finding.source) || t("findingFallback", { index: position });
  const points = Array.isArray(finding.key_points)
    ? finding.key_points.filter((p): p is string => typeof p === "string")
    : [];
  return (
    <li className="space-y-1">
      <div className="flex items-start justify-between gap-3">
        <p className="min-w-0 break-words font-medium text-[var(--color-text)]">
          {source}
        </p>
        {onRemove && finding.from_studio !== true ? (
          <NeonButton
            size="sm"
            variant="outline"
            aria-label={t("removeSourceLabel", { source })}
            onClick={() => {
              onRemove(position);
            }}
          >
            {t("removeSource")}
          </NeonButton>
        ) : null}
      </div>
      <FindingReference finding={finding} />
      {finding.unread === true ? (
        <UnreadLink
          source={source}
          onPaste={
            onPaste
              ? (text) => {
                  onPaste(position, text);
                }
              : undefined
          }
        />
      ) : null}
      <FindingPoints points={points} />
    </li>
  );
}

export function ResearchPhaseReview({
  state,
  onRemoveSource,
  onPasteText,
}: Readonly<ResearchPhaseReviewProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow.review");
  return (
    <div className="space-y-3">
      <RoundAnswerLine state={state} phase={EDITORIAL_PHASES.RESEARCH} />
      {state.research_findings.length > 0 ? (
        <div className="space-y-2 rounded-md border border-[var(--color-border)] bg-[var(--color-background)] p-3 text-sm">
          <p className="font-medium">{t("researchTitle")}</p>
          <ul className="space-y-2">
            {state.research_findings.map((finding, index) => (
              <Finding
                key={`${asString(finding.source)}-${String(index)}`}
                finding={finding}
                position={index + 1}
                onRemove={onRemoveSource}
                onPaste={onPasteText}
              />
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
