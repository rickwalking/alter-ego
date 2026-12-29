"use client";

import { CREATE_STEP_ORDER } from "@/app/dashboard/create/step-ids";
import { cn } from "@/lib/utils";
import { Example, useExample } from "./example";
import { StepName } from "./step-name";

/** The steps the autopilot approves, and the last one where it waits. */
export function AutopilotExample(): React.ReactElement {
  const t = useExample();
  const [, ...steps] = CREATE_STEP_ORDER;
  return (
    <Example title={t("trackTitle")}>
      <ol className="m-0 flex list-none flex-col p-0 md:flex-row">
        {steps.map((step, at) => {
          const waits = at === steps.length - 1;
          return (
            <li
              key={step}
              className="relative flex-1 pb-5 pl-7 last:pb-0 md:pt-7 md:pr-4 md:pb-0 md:pl-0"
            >
              {waits ? null : (
                <span
                  aria-hidden="true"
                  className="absolute top-2 bottom-0 left-[7px] w-px bg-neon-teal md:right-0 md:bottom-auto md:left-0 md:h-px md:w-full"
                />
              )}
              <span
                aria-hidden="true"
                className={cn(
                  "absolute top-1 left-0 h-[15px] w-[15px] md:top-px",
                  waits
                    ? "border-2 border-neon-cyan! bg-bg-card"
                    : "rounded-full bg-neon-teal",
                )}
              />
              <span className="block text-sm font-semibold text-text-primary">
                <StepName stepId={step} />
              </span>
              <span
                className={cn(
                  "block text-[13px] leading-5",
                  waits ? "text-neon-cyan" : "text-text-muted",
                )}
              >
                {t(waits ? "waits" : "approves")}
              </span>
            </li>
          );
        })}
      </ol>
    </Example>
  );
}
