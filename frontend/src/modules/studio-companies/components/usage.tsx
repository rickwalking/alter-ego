import { useTranslations } from "next-intl";
import { NEARLY_USED_UP } from "../constants";
import type { UsageProps } from "../types";

const WHOLE = 100;

/** How much of a limit is used; nothing left counts as all of it. */
function shareOf(used: number, limit: number): number {
  return limit === 0 ? 1 : Math.min(used / limit, 1);
}

/** One number of today with its limit, and a bar that warns when little is left. */
export function Usage({
  label,
  used,
  limit,
}: Readonly<UsageProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.list");
  const share = limit === null ? null : shareOf(used, limit);
  return (
    <div className="min-w-0">
      <span className="block text-xs text-text-muted lg:sr-only">{label}</span>
      <span className="tabular-nums text-text-primary">
        {limit === null ? t("noLimit", { used }) : t("used", { used, limit })}
      </span>
      {share !== null && (
        <span
          aria-hidden="true"
          className="mt-1.5 block h-1 overflow-hidden rounded-full bg-[rgb(var(--rgb-fg)/0.12)]"
        >
          <span
            className={`block h-full ${share >= NEARLY_USED_UP ? "bg-neon-amber" : "bg-neon-cyan"}`}
            style={{ width: `${share * WHOLE}%` }}
          />
        </span>
      )}
    </div>
  );
}
