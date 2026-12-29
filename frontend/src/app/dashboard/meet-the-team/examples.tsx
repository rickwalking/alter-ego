"use client";

import { cn } from "@/lib/utils";
import { Example, useExample } from "./example";

const SLIDE_COUNT = 5;
const SLIDE_NUMBERS = Array.from({ length: SLIDE_COUNT }, (_, at) => at + 1);
/** The slide the reviewer points at. */
const MARKED_SLIDE = 3;

/** What the person writes in the brief. */
export function BriefExample(): React.ReactElement {
  const t = useExample();
  return (
    <dl className="m-0 space-y-3 text-[15px] leading-6">
      <div>
        <dt className="text-[13px] text-text-muted">{t("topicLabel")}</dt>
        <dd className="m-0 text-text-primary">{t("topic")}</dd>
      </div>
      <div>
        <dt className="text-[13px] text-text-muted">{t("audienceLabel")}</dt>
        <dd className="m-0 text-text-primary">{t("audience")}</dd>
      </div>
    </dl>
  );
}

const SOURCES = [
  { key: "source1", kept: true },
  { key: "source2", kept: true },
  { key: "source3", kept: false },
] as const;

/** Sources that stay, and one that is about something else. */
export function SourcesExample(): React.ReactElement {
  const t = useExample();
  return (
    <Example title={t("sourcesTitle")}>
      <ul className="m-0 list-none divide-y divide-[color:var(--color-neon-card-border)] p-0 text-sm">
        {SOURCES.map(({ key, kept }) => (
          <li
            key={key}
            className="flex items-baseline justify-between gap-4 py-2.5"
          >
            <span
              className={cn(
                "min-w-0",
                kept
                  ? "text-text-primary"
                  : "text-text-muted line-through decoration-1",
              )}
            >
              {t(key)}
            </span>
            <span
              className={cn(
                "shrink-0 text-[13px]",
                kept ? "text-neon-green" : "text-text-muted",
              )}
            >
              {t(kept ? "kept" : "dropped")}
            </span>
          </li>
        ))}
      </ul>
    </Example>
  );
}

/** The order of the slides, the one that opens in larger letters. */
export function OutlineExample(): React.ReactElement {
  const t = useExample();
  return (
    <Example title={t("storyTitle")}>
      <ol className="m-0 list-none space-y-2 p-0">
        {SLIDE_NUMBERS.map((number) => (
          <li
            key={number}
            className={cn(
              "flex gap-3",
              number === 1
                ? "pb-1 text-xl font-bold leading-7 text-text-primary"
                : "text-sm leading-5 text-text-muted",
            )}
          >
            <span className="w-4 shrink-0 tabular-nums">{number}</span>
            <span className="min-w-0">{t(`slide${number}`)}</span>
          </li>
        ))}
      </ol>
    </Example>
  );
}

/** The slides in a row, one of them marked, and what the reviewer says about it. */
export function ReviewExample(): React.ReactElement {
  const t = useExample();
  return (
    <Example title={t("reviewTitle")}>
      <div aria-hidden="true" className="flex max-w-sm gap-2">
        {SLIDE_NUMBERS.map((number) => (
          <span
            key={number}
            className={cn(
              "flex aspect-[4/5] flex-1 items-end border p-1.5 text-xs tabular-nums",
              number === MARKED_SLIDE
                ? "border-neon-amber! bg-neon-amber-dim font-bold text-neon-amber"
                : "border-[color:var(--color-neon-card-border)] text-text-muted",
            )}
          >
            {number}
          </span>
        ))}
      </div>
      <p className="mt-3 max-w-sm text-sm leading-5 text-text-primary">
        {t("point")}
      </p>
    </Example>
  );
}
