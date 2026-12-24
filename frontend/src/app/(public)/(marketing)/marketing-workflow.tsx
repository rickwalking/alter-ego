import type { MarketingSectionTextProps } from "@/app/(public)/(marketing)/types";

const LABEL_ID = "workflow-label";
const STEP_SEPARATOR = "; ";
const SCENARIO_SEPARATOR = ". ";

/** The message keys of the scenarios and their steps, in display order. */
const SCENARIOS = [
  { id: "documents", steps: ["question", "search", "answer", "handover"] },
  { id: "reply", steps: ["request", "draft", "approval", "sent"] },
  { id: "prompt", steps: ["version", "run", "compare", "release"] },
] as const;

/**
 * Three example workflows that take turns. The motion and the pause control are
 * CSS only (`.workflow-*` in `globals.css`), so they work without JavaScript, and
 * reduced motion leaves the first scenario still. Screen readers get one
 * description instead of the frames.
 */
export function MarketingWorkflow({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  const scenarios = SCENARIOS.map(({ id, steps }) => ({
    id,
    steps: steps.map((step) => t(`workflow.scenarios.${id}.${step}`)),
  }));
  return (
    <figure
      aria-labelledby={LABEL_ID}
      className="workflow w-full min-w-0 max-w-[480px] overflow-hidden rounded-lg border border-[rgba(0,212,255,0.15)] bg-bg-deep shadow-[0_0_40px_rgba(0,212,255,0.05)] max-[900px]:max-w-full"
      data-testid="hero-workflow"
    >
      <figcaption
        id={LABEL_ID}
        className="border-b border-[rgba(0,212,255,0.08)] bg-[rgba(0,212,255,0.04)] px-5 py-3 font-mono text-xs text-text-muted"
      >
        {t("workflow.label")}
      </figcaption>
      <p className="sr-only" data-testid="workflow-description">
        {scenarios
          .map(({ steps }) => steps.join(STEP_SEPARATOR))
          .join(SCENARIO_SEPARATOR)}
      </p>
      <div
        aria-hidden="true"
        className="grid px-5 py-6 font-mono text-[13px] leading-relaxed"
        data-testid="workflow-frames"
      >
        {scenarios.map(({ id, steps }) => (
          <ol
            key={id}
            className="workflow-scenario col-start-1 row-start-1 list-none space-y-3 p-0"
          >
            {steps.map((step, index) => (
              <li key={step} className="workflow-step flex gap-3">
                <span
                  className={index === 0 ? "text-neon-teal" : "text-neon-cyan"}
                >
                  {index === 0 ? "▸" : "→"}
                </span>
                <span className="min-w-0 text-text-primary">{step}</span>
              </li>
            ))}
          </ol>
        ))}
      </div>
      <label className="workflow-pause cursor-pointer items-center gap-2 border-t border-[rgba(0,212,255,0.08)] px-5 py-3 text-xs text-text-muted">
        <input
          type="checkbox"
          className="size-4 scheme-dark accent-neon-cyan"
        />
        {t("workflow.pause")}
      </label>
    </figure>
  );
}
