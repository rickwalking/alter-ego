"use client";

import { useTranslations } from "next-intl";
import { TextButton } from "@/modules/publishing";
import {
  useFieldErrorMessage,
  useViolationFieldLabel,
} from "@/modules/editorial";
import { cn } from "@/lib/utils";
import type { ReviewPoint } from "./review-points";
import { SideHeading } from "./side-heading";

interface ReviewFindingsProps {
  points: readonly ReviewPoint[];
  onSeeSlide: (number: number) => void;
}

/** What a point says, in the page's language. */
function usePointText(): (point: ReviewPoint) => string {
  const t = useTranslations("reviewPage.findings");
  const message = useFieldErrorMessage();
  const fieldLabel = useViolationFieldLabel();
  return (point) => {
    if (point.kind === "notScored") {
      return t("notScored");
    }
    if (point.kind === "score") {
      const { name, score, threshold, feedback } = point.row;
      return `${t("score", { name, score, threshold })} ${feedback}`.trim();
    }
    const label = fieldLabel(point.violation);
    const text = message(point.violation);
    return label ? `${label}: ${text}` : text;
  };
}

function useSummary(points: readonly ReviewPoint[]): string {
  const t = useTranslations("reviewPage.findings");
  const holding = points.filter((point) => point.holds).length;
  if (holding > 0) {
    return t("holding", { count: holding });
  }
  return t("toLookAt", { count: points.length });
}

/** What the reviewer found, each with the way to its slide. */
export function ReviewFindings({
  points,
  onSeeSlide,
}: Readonly<ReviewFindingsProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.findings");
  const textOf = usePointText();
  return (
    <section aria-label={t("title")}>
      <SideHeading line={useSummary(points)} title="reviewed" />
      <ul>
        {points.map((point) => (
          <li
            key={point.id}
            className="flex gap-3 border-t border-[var(--color-border)] py-3"
          >
            <p
              className={cn(
                "min-w-0 flex-1 break-words",
                point.holds && "text-neon-red",
              )}
            >
              {textOf(point)}
            </p>
            {point.slides.length > 0 ? (
              <span className="flex shrink-0 flex-col items-end gap-1">
                {point.slides.map((number) => (
                  <TextButton key={number} onClick={() => onSeeSlide(number)}>
                    {t("seeSlide", { number })}
                  </TextButton>
                ))}
              </span>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  );
}
