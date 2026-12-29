"use client";

import { useLocale } from "next-intl";
import { formatLocaleDate } from "@/lib/locale-format";
import { asString } from "../create-phase-review-helpers";

const WEB_ADDRESS = /^https?:\/\//;
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const MIDDAY = "T12:00:00Z";
const BETWEEN_FACTS = ", ";

/** Who published a page, who wrote it, when and where; an unknown fact is left out. */
export function FindingReference({
  finding,
}: Readonly<{
  finding: Record<string, unknown>;
}>): React.ReactElement | null {
  const locale = useLocale();
  const address = asString(finding.url);
  if (!WEB_ADDRESS.test(address)) {
    return null;
  }
  const day = asString(finding.published);
  const facts = [
    asString(finding.publisher),
    asString(finding.author),
    DAY.test(day) ? formatLocaleDate(`${day}${MIDDAY}`, locale) : "",
  ].filter(Boolean);
  return (
    <p className="break-words text-xs text-[var(--color-text-muted)]">
      {facts.length > 0 ? `${facts.join(BETWEEN_FACTS)}${BETWEEN_FACTS}` : null}
      <a
        href={address}
        target="_blank"
        rel="noopener noreferrer"
        className="underline"
      >
        {address}
      </a>
    </p>
  );
}
