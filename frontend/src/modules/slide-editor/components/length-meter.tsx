import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import type { LengthMeterProps } from "../types";

/** How much of the room for a text is used. */
export function LengthMeter({
  length,
  max,
}: Readonly<LengthMeterProps>): React.ReactElement {
  const t = useTranslations("slideEditor.text");
  const over = length > max;
  return (
    <div>
      <div className="flex justify-between text-sm">
        <span className="font-semibold">{t("length")}</span>
        <span className={cn("tabular-nums", over && "text-neon-red")}>
          {t("lengthOf", { length, max })}
        </span>
      </div>
      <div
        aria-hidden="true"
        className="mt-2 h-1 overflow-hidden rounded-sm bg-bg-elevated"
      >
        <div
          className={cn("h-full", over ? "bg-neon-red" : "bg-neon-cyan")}
          style={{ width: `${Math.min(100, (length / max) * 100)}%` }}
        />
      </div>
      {over ? (
        <p className="mt-1.5 text-sm text-neon-red">
          {t("tooLong", { over: length - max })}
        </p>
      ) : null}
    </div>
  );
}
