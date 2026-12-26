import { useTranslations } from "next-intl";
import { MAX_SIZE_STEP, MIN_SIZE_STEP } from "../constants";
import type { SizeControlProps } from "../types";

const STEP_BUTTON =
  "h-11 min-w-11 px-2 text-sm text-text-primary hover:bg-neon-cyan-dim disabled:opacity-40 lg:h-9";

/** The size of a text in steps, with the size it has on the slide. */
export function SizeControl({
  step,
  pixels,
  disabled,
  onStep,
}: Readonly<SizeControlProps>): React.ReactElement {
  const t = useTranslations("slideEditor.text");
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-sm font-semibold">{t("size")}</span>
      <div
        role="group"
        aria-label={t("size")}
        className="flex items-center rounded-md border border-[var(--color-neon-card-border)]"
      >
        <button
          type="button"
          className={STEP_BUTTON}
          aria-label={t("smaller")}
          disabled={disabled || step <= MIN_SIZE_STEP}
          onClick={() => onStep(step - 1)}
        >
          A−
        </button>
        <output className="min-w-16 text-center text-sm tabular-nums">
          {pixels === null ? t("step", { step }) : t("pixels", { pixels })}
        </output>
        <button
          type="button"
          className={STEP_BUTTON}
          aria-label={t("larger")}
          disabled={disabled || step >= MAX_SIZE_STEP}
          onClick={() => onStep(step + 1)}
        >
          A+
        </button>
      </div>
    </div>
  );
}
