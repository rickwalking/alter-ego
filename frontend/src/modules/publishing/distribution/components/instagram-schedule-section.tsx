"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  SCHEDULE_ERROR_FALLBACK_KEY,
  SCHEDULE_ERROR_MESSAGE_KEYS,
} from "@/constants/instagram-schedule";
import {
  brasiliaToIso,
  formatScheduledAt,
} from "@/modules/publishing/distribution/lib/schedule-time";
import type {
  InstagramScheduleSectionProps,
  ScheduleErrorProps,
  ScheduleOtherTimeProps,
  SchedulePickerProps,
  ScheduleTimesProps,
} from "./types";

const STAR = "⭐";
const BUTTON_CLASS =
  "rounded-md border border-[var(--color-border)] px-3 py-1.5 text-sm hover:bg-[var(--color-background)] disabled:cursor-not-allowed disabled:opacity-50";
const CHIP_CLASS =
  "rounded-md border px-2.5 py-1 text-xs disabled:cursor-not-allowed disabled:opacity-50";
const CHIP_SELECTED =
  "border-[var(--color-primary)] bg-[var(--color-background)]";
const CHIP_IDLE = "border-[var(--color-border)]";

/** A picked day's recommended times, best first, each with its reason. */
function ScheduleTimes({
  day,
  disabled,
  onPick,
}: Readonly<ScheduleTimesProps>): React.ReactElement {
  const t = useTranslations("publish.schedule");
  return (
    <ul className="space-y-1" aria-label={t("timesLabel", { day: day.label })}>
      {day.times.map((slot) => (
        <li key={slot.at}>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onPick(slot.at)}
            className={BUTTON_CLASS}
          >
            {t("timeLine", { time: slot.time, reason: slot.reason })}
          </button>
        </li>
      ))}
    </ul>
  );
}

/** Any other Brasília date and time. */
function ScheduleOtherTime({
  disabled,
  onPick,
}: Readonly<ScheduleOtherTimeProps>): React.ReactElement {
  const t = useTranslations("publish.schedule");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const at = brasiliaToIso(date, time);
  return (
    <div className="flex flex-wrap items-center gap-2">
      <input
        type="date"
        aria-label={t("otherDate")}
        value={date}
        onChange={(event) => setDate(event.target.value)}
        className="rounded-md border border-[var(--color-border)] bg-transparent px-2 py-1 text-sm"
      />
      <input
        type="time"
        aria-label={t("otherTime")}
        value={time}
        onChange={(event) => setTime(event.target.value)}
        className="rounded-md border border-[var(--color-border)] bg-transparent px-2 py-1 text-sm"
      />
      <button
        type="button"
        disabled={disabled || at === null}
        onClick={() => at && onPick(at)}
        className={BUTTON_CLASS}
      >
        {t("confirmOther")}
      </button>
    </div>
  );
}

/** The day chips (best days starred), the chosen day's times, another time. */
function SchedulePicker({
  controls,
  onDone,
}: Readonly<SchedulePickerProps>): React.ReactElement {
  const t = useTranslations("publish.schedule");
  const [picked, setPicked] = useState<string | null>(null);
  const day =
    controls.days.find((option) => option.day === picked) ??
    controls.days.find((option) => option.starred) ??
    controls.days[0];
  const pick = async (at: string): Promise<void> => {
    if (await controls.schedule(at)) {
      onDone();
    }
  };
  return (
    <div className="space-y-2 rounded-md border border-[var(--color-border)] p-3">
      <p className="text-[var(--color-text-muted)] text-xs">{t("chooseDay")}</p>
      {controls.loadingDays && <p className="text-xs">{t("loading")}</p>}
      <div
        className="flex flex-wrap gap-1"
        role="group"
        aria-label={t("daysLabel")}
      >
        {controls.days.map((option) => (
          <button
            key={option.day}
            type="button"
            aria-pressed={option.day === day?.day}
            onClick={() => setPicked(option.day)}
            className={`${CHIP_CLASS} ${option.day === day?.day ? CHIP_SELECTED : CHIP_IDLE}`}
          >
            {option.starred ? `${option.label} ${STAR}` : option.label}
          </button>
        ))}
      </div>
      {day && (
        <ScheduleTimes
          day={day}
          disabled={controls.pending}
          onPick={(at) => void pick(at)}
        />
      )}
      <ScheduleOtherTime
        disabled={controls.pending}
        onPick={(at) => void pick(at)}
      />
      <button type="button" onClick={onDone} className={BUTTON_CLASS}>
        {t("close")}
      </button>
    </div>
  );
}

/** The refusal message of the last schedule action. */
function ScheduleError({
  code,
}: Readonly<ScheduleErrorProps>): React.ReactElement | null {
  const t = useTranslations("publish.schedule");
  if (code === null) {
    return null;
  }
  return (
    <p role="alert" className="text-destructive text-xs">
      {t(SCHEDULE_ERROR_MESSAGE_KEYS[code] ?? SCHEDULE_ERROR_FALLBACK_KEY)}
    </p>
  );
}

/**
 * "Agendar" next to "Publicar agora": pick a recommended slot or another
 * Brasília time. While scheduled (from the site or Telegram) it shows the time,
 * "Mudar horário" and "Cancelar agendamento".
 */
export function InstagramScheduleSection({
  controls,
  blocked = false,
}: Readonly<InstagramScheduleSectionProps>): React.ReactElement {
  const t = useTranslations("publish.schedule");
  const locale = useLocale();
  const [editing, setEditing] = useState(false);
  const disabled = controls.pending || blocked;
  const open = (): void => {
    controls.openPicker();
    setEditing(true);
  };
  return (
    <div className="space-y-2">
      {controls.scheduledAt && (
        <p role="status" className="text-sm">
          {t("scheduledFor", {
            when: formatScheduledAt(controls.scheduledAt, locale),
          })}
        </p>
      )}
      {!editing && (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={open}
            disabled={disabled}
            className={BUTTON_CLASS}
          >
            {controls.scheduledAt ? t("change") : t("schedule")}
          </button>
          {controls.scheduledAt && (
            <button
              type="button"
              disabled={disabled}
              onClick={() => void controls.unschedule()}
              className={BUTTON_CLASS}
            >
              {t("cancel")}
            </button>
          )}
        </div>
      )}
      {editing && !blocked && (
        <SchedulePicker controls={controls} onDone={() => setEditing(false)} />
      )}
      <ScheduleError code={controls.errorCode} />
    </div>
  );
}
