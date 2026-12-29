"use client";

import { useTranslations } from "next-intl";
import { TextButton } from "@/modules/publishing";
import {
  useFieldErrorMessage,
  useViolationFieldLabel,
} from "@/modules/editorial";
import { cn } from "@/lib/utils";
import { isReviewCheck, type CarouselCheck } from "./final-review";
import type { ReviewPoint } from "./review-points";
import { SideHeading } from "./side-heading";

interface ReviewFindingsProps {
  points: readonly ReviewPoint[];
  check: CarouselCheck;
  onSeeSlide: (number: number) => void;
  onCheckAgain: () => void;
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

/** How it stands; "nothing" is said only when every check ran. */
function useSummary({
  points,
  check,
}: Readonly<Pick<ReviewFindingsProps, "points" | "check">>): string {
  const t = useTranslations("reviewPage.findings");
  const holding = points.filter((point) => point.holds).length;
  if (holding > 0) {
    return t("holding", { count: holding });
  }
  if (points.length === 0 && check.progress !== "done") {
    return t(check.progress);
  }
  if (points.length === 0 && check.notChecked.length > 0) {
    return t("nothingInChecked");
  }
  return t("toLookAt", { count: points.length });
}

const ROW = "flex gap-3 border-t border-[var(--color-border)] py-3";

/** What the reviewer could not look at, unless the summary says it already. */
function NotChecked({
  points,
  check,
  onCheckAgain,
}: Readonly<
  Pick<ReviewFindingsProps, "points" | "check" | "onCheckAgain">
>): React.JSX.Element | null {
  const t = useTranslations("reviewPage.findings");
  const { progress, notChecked } = check;
  if (progress !== "unknown" && notChecked.length === 0) {
    return null;
  }
  const checks = notChecked
    .map((name) => (isReviewCheck(name) ? t(`checks.${name}`) : name))
    .join(", ");
  const unknown = points.length > 0 ? t("unknown") : null;
  return (
    <div className={ROW}>
      <p className="min-w-0 flex-1 break-words">
        {checks ? t("notChecked", { checks }) : unknown}
      </p>
      <TextButton onClick={onCheckAgain}>{t("checkAgain")}</TextButton>
    </div>
  );
}

/** What the reviewer found, each with the way to its slide. */
export function ReviewFindings({
  points,
  check,
  onSeeSlide,
  onCheckAgain,
}: Readonly<ReviewFindingsProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.findings");
  const textOf = usePointText();
  return (
    <section aria-label={t("title")}>
      <SideHeading line={useSummary({ points, check })} title="reviewed" />
      <ul>
        {points.map((point) => (
          <li key={point.id} className={ROW}>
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
      <NotChecked points={points} check={check} onCheckAgain={onCheckAgain} />
    </section>
  );
}
