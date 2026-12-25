"use client";

import { useLocale, useTranslations } from "next-intl";
import { nextCallDays, visitorTimeZone, type CallDay } from "@/lib/call-times";
import {
  DASHBOARD_CHAT_TEXT,
  DASHBOARD_CHAT_TEXT_MUTED,
} from "@/modules/editorial-operations";
import type { CallTimes } from "@/schemas/chat";

const SCHEDULER_LINK = {
  target: "_blank",
  rel: "noopener noreferrer",
} as const;
const FOCUS =
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan";

/** The open times of one day, each a link to the form with that time. */
function CallDayTimes({ label, times }: Readonly<CallDay>): React.ReactElement {
  const t = useTranslations("chat.callTimes");
  return (
    <li>
      <p className="mb-2 text-sm" style={{ color: DASHBOARD_CHAT_TEXT }}>
        {label}
      </p>
      <ul
        aria-label={label}
        className="grid list-none grid-cols-2 gap-2 p-0 sm:flex sm:flex-wrap"
      >
        {times.map((time) => (
          <li key={time.start}>
            <a
              {...SCHEDULER_LINK}
              href={time.href}
              aria-label={t("pick", { day: label, time: time.label })}
              className={`flex min-h-11 items-center justify-center rounded-md border border-neon-cyan px-3 text-sm font-semibold text-neon-cyan no-underline hover:bg-neon-cyan/8 ${FOCUS}`}
            >
              {time.label}
            </a>
          </li>
        ))}
      </ul>
    </li>
  );
}

/**
 * Open times for a call in the visitor's own time zone. The times and the
 * address come from the scheduler through the backend; picking one opens the
 * scheduler's form in a new tab, so the conversation stays.
 */
export function ChatCallTimes({
  callTimes,
}: Readonly<{ callTimes: CallTimes }>): React.ReactElement {
  const t = useTranslations("chat.callTimes");
  const locale = useLocale();
  const zone = visitorTimeZone();
  return (
    <section
      aria-label={t("title")}
      className="mt-3 flex flex-col gap-4 rounded-lg border border-neon-cyan/20 bg-bg-card p-4 text-sm"
      style={{ color: DASHBOARD_CHAT_TEXT_MUTED }}
    >
      <div>
        <h3
          className="text-base font-semibold"
          style={{ color: DASHBOARD_CHAT_TEXT }}
        >
          {t("title")}
        </h3>
        <p className="mt-1">{t("zone", { zone: zone.replaceAll("_", " ") })}</p>
      </div>
      <ul className="flex list-none flex-col gap-4 p-0">
        {nextCallDays(callTimes, locale, zone).map((day) => (
          <CallDayTimes key={day.label} {...day} />
        ))}
      </ul>
      <p>{t("note")}</p>
      <a
        {...SCHEDULER_LINK}
        href={callTimes.url}
        className={`flex min-h-11 items-center self-start text-neon-cyan underline underline-offset-4 ${FOCUS}`}
      >
        {t("more")}
      </a>
    </section>
  );
}
