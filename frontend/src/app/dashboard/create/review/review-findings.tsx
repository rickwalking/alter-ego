"use client";

import { useTranslations } from "next-intl";
import { TextButton } from "@/modules/publishing";
import { useViolationSentence } from "@/modules/editorial";
import { cn } from "@/lib/utils";
import { isReviewCheck, type CarouselCheck } from "./final-review";
import {
  findingsOf,
  type ReviewFinding,
  type ReviewPoint,
} from "./review-points";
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
  const sentence = useViolationSentence();
  return (point) => {
    if (point.kind === "notScored") {
      return t("notScored");
    }
    if (point.kind === "score") {
      const { name, score, threshold, feedback } = point.row;
      return `${t("score", { name, score, threshold })} ${feedback}`.trim();
    }
    return sentence(point.violation);
  };
}

/** How it stands; "nothing" is said only when every check ran. */
function useSummary(
  points: readonly ReviewFinding[],
  check: CarouselCheck,
): string {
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
  hasPoints,
  check,
  onCheckAgain,
}: Readonly<
  { hasPoints: boolean } & Pick<ReviewFindingsProps, "check" | "onCheckAgain">
>): React.JSX.Element | null {
  const t = useTranslations("reviewPage.findings");
  const { progress, notChecked } = check;
  if (progress !== "unknown" && notChecked.length === 0) {
    return null;
  }
  const checks = notChecked
    .map((name) => (isReviewCheck(name) ? t(`checks.${name}`) : name))
    .join(", ");
  const unknown = hasPoints ? t("unknown") : null;
  return (
    <div className={ROW}>
      <p className="min-w-0 flex-1 break-words">
        {checks ? t("notChecked", { checks }) : unknown}
      </p>
      <TextButton onClick={onCheckAgain}>{t("checkAgain")}</TextButton>
    </div>
  );
}

/** The ways to the slides of one finding: "Show slide 1, 2, 3". */
function SlideLinks({
  slides,
  onSeeSlide,
}: Readonly<
  Pick<ReviewFinding, "slides"> & Pick<ReviewFindingsProps, "onSeeSlide">
>): React.JSX.Element | null {
  const t = useTranslations("reviewPage.findings");
  if (slides.length === 0) {
    return null;
  }
  return (
    <span className="flex max-w-[50%] shrink-0 flex-wrap items-start justify-end gap-x-3 gap-y-1">
      {slides.map((number, at) => (
        <TextButton key={number} onClick={() => onSeeSlide(number)}>
          {at === 0 ? (
            t("seeSlide", { number })
          ) : (
            <>
              <span aria-hidden="true" className="min-w-4 text-center">
                {number}
              </span>
              <span className="sr-only">{t("seeSlide", { number })}</span>
            </>
          )}
        </TextButton>
      ))}
    </span>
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
  const findings = findingsOf(points, usePointText());
  const summary = useSummary(findings, check);
  return (
    <section aria-label={t("title")}>
      <SideHeading line={summary} title="reviewed" />
      <ul>
        {findings.map(({ text, holds, slides }) => (
          <li key={text} className={ROW}>
            <p
              className={cn(
                "min-w-0 flex-1 break-words",
                holds && "text-neon-red",
              )}
            >
              {text}
            </p>
            <SlideLinks slides={slides} onSeeSlide={onSeeSlide} />
          </li>
        ))}
      </ul>
      <NotChecked
        hasPoints={points.length > 0}
        check={check}
        onCheckAgain={onCheckAgain}
      />
    </section>
  );
}
