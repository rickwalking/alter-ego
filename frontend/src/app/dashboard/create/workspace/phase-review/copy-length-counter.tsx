"use client";

import { useTranslations } from "next-intl";
import {
  measureBudgetUsage,
  type PresentationFieldBudget,
} from "@/modules/editorial";

/**
 * The length of a text under it. Always shows the
 * character count; with a known budget it shows ``n/max`` (and lines) and turns
 * into an alert once the copy is over budget.
 */
export function CopyLengthCounter({
  value,
  budget,
}: Readonly<{
  value: string;
  budget: PresentationFieldBudget | null;
}>): React.ReactElement {
  const tCopy = useTranslations("editorialWorkflow.review.copyField");
  const usage = measureBudgetUsage(value, budget);
  const parts = [
    budget
      ? tCopy("charsOfMax", {
          count: usage.characters,
          max: budget.maxCharacters,
        })
      : tCopy("chars", { count: usage.characters }),
  ];
  if (budget?.maxLines !== undefined) {
    parts.push(
      tCopy("linesOfMax", { count: usage.lines, max: budget.maxLines }),
    );
  }
  if (usage.exceeded) {
    parts.push(tCopy("overBudget"));
  }
  return (
    <p
      className={
        usage.exceeded
          ? "text-destructive text-xs"
          : "text-[var(--color-text-muted)] text-xs"
      }
      role={usage.exceeded ? "alert" : undefined}
      data-testid="copy-length-counter"
    >
      {parts.join(" · ")}
    </p>
  );
}
