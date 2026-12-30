"use client";

import { Example, useExample } from "./example";

/** The slide shown before and after its look. */
const DRAWN_SLIDE = 4;

/** A closed jar of coffee beans, in the two colors of the studio. */
function Jar(): React.ReactElement {
  return (
    <svg
      viewBox="0 0 120 120"
      aria-hidden="true"
      className="absolute inset-x-0 bottom-0 h-[58%] w-full"
      fill="none"
      stroke="currentColor"
      strokeWidth="3"
      strokeLinejoin="round"
    >
      <rect x="34" y="14" width="52" height="14" rx="3" fill="currentColor" />
      <path d="M38 28h44c0 9 12 12 12 24v68H26V52c0-12 12-15 12-24Z" />
      <path d="M26 72h68v48H26z" fill="currentColor" stroke="none" />
      <g stroke="rgb(var(--rgb-accent))" strokeWidth="2.5">
        {JAR_BEANS.map(([x, y, turn]) => (
          <g
            key={`${x}-${y}`}
            transform={`translate(${x} ${y}) rotate(${turn})`}
          >
            <ellipse rx="8" ry="5.5" />
            <path d="M-7 0c4-3 9 3 14 0" />
          </g>
        ))}
      </g>
    </svg>
  );
}

const JAR_BEANS: readonly (readonly [number, number, number])[] = [
  [38, 83, 20],
  [58, 81, -30],
  [80, 84, 45],
  [46, 99, -50],
  [68, 98, 15],
  [86, 103, -20],
  [36, 114, 10],
  [58, 115, 40],
  [78, 117, -10],
];

/** One slide with its text only, and the same one with its look. */
export function SlidesExample(): React.ReactElement {
  const t = useExample();
  const words = (
    <>
      <span className="block text-base font-bold leading-5">
        {t(`slide${DRAWN_SLIDE}`)}
      </span>
      <span className="mt-1.5 block text-xs leading-4">{t("slideBody")}</span>
    </>
  );
  return (
    <Example title={t("slidesTitle")}>
      <div className="flex max-w-sm items-start">
        <p className="aspect-[4/5] w-[46%] shrink-0 -rotate-2 border border-[color:var(--color-neon-card-border)] bg-bg-card p-4 text-text-primary">
          {words}
        </p>
        <div
          aria-hidden="true"
          className="relative mt-10 -ml-3 aspect-[4/5] w-[56%] shrink-0 rotate-1 overflow-hidden p-4"
          style={{
            background: "rgb(var(--rgb-accent))",
            color: "rgb(var(--rgb-ground))",
          }}
        >
          {words}
          <Jar />
        </div>
      </div>
    </Example>
  );
}
