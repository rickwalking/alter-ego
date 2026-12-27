"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { LINKEDIN_STATE } from "@/schemas/linkedin";
import { ScheduleOtherTime } from "../instagram-schedule-section";
import { ChannelLink, TextButton } from "./channel-block";
import type {
  LinkedInActionsProps,
  LinkedInPostProps,
  LinkedInPreviewProps,
} from "./types";

const PROFILE_URL = "https://www.linkedin.com/in/me/recent-activity/all/";

/** What goes out and where. */
function LinkedInPost({
  ask,
  text,
  language,
  name,
}: Readonly<LinkedInPostProps>): React.ReactElement {
  const t = useTranslations("reviewPage.linkedin");
  return (
    <>
      <p className="text-sm">
        {t(ask, { name, language: t(`languages.${language}`) })}
      </p>
      <p
        tabIndex={0}
        className="max-h-48 overflow-y-auto whitespace-pre-wrap break-words text-sm text-text-muted"
      >
        {text}
      </p>
    </>
  );
}

/** The last look before it goes. */
function LinkedInPreview({
  controls,
  text,
  language,
  name,
  closed,
  onDone,
}: Readonly<LinkedInPreviewProps>): React.ReactElement {
  const t = useTranslations("reviewPage.linkedin");
  const looked = controls.standing?.post.state === LINKEDIN_STATE.UNKNOWN;
  const publish = async (): Promise<void> => {
    await controls.publish({ text, looked });
    onDone();
  };
  return (
    <div className="space-y-3 rounded-md border border-[var(--color-border)] p-3">
      <LinkedInPost ask="ask" text={text} language={language} name={name} />
      <div className="flex flex-wrap items-center gap-4">
        <NeonButton
          disabled={closed}
          loading={controls.pending}
          onClick={() => void publish()}
        >
          {t("confirm")}
        </NeonButton>
        <TextButton disabled={controls.pending} onClick={onDone}>
          {t("back")}
        </TextButton>
      </div>
    </div>
  );
}

/** Publish now, at a time, or take the time back. */
export function LinkedInActions(
  props: Readonly<LinkedInActionsProps>,
): React.ReactElement {
  const { controls, text, language, closed } = props;
  const t = useTranslations("reviewPage.linkedin");
  const [open, setOpen] = useState<"now" | "later" | null>(null);
  const state = controls.standing?.post.state;
  const scheduled = state === LINKEDIN_STATE.SCHEDULED;
  const lost = state === LINKEDIN_STATE.UNKNOWN;
  const disabled = closed || controls.pending;
  const close = (): void => setOpen(null);
  if (open === "now") {
    return <LinkedInPreview {...props} onDone={close} />;
  }
  if (open === "later") {
    const schedule = async (at: string): Promise<void> => {
      if (await controls.publish({ text, at })) {
        close();
      }
    };
    return (
      <div className="space-y-2 rounded-md border border-[var(--color-border)] p-3">
        <LinkedInPost
          ask="askLater"
          text={text}
          language={language}
          name={props.name}
        />
        <p className="text-sm text-text-muted">{t("pickTime")}</p>
        <ScheduleOtherTime
          disabled={disabled}
          onPick={(at) => void schedule(at)}
        />
        <TextButton onClick={close}>{t("back")}</TextButton>
      </div>
    );
  }
  if (lost) {
    return (
      <div className="flex flex-wrap gap-4">
        <ChannelLink href={PROFILE_URL}>{t("openProfile")}</ChannelLink>
        <TextButton disabled={disabled} onClick={() => setOpen("now")}>
          {t("notThere")}
        </TextButton>
      </div>
    );
  }
  return (
    <div className="flex flex-wrap items-center gap-4">
      <NeonButton disabled={disabled} onClick={() => setOpen("now")}>
        {state === LINKEDIN_STATE.FAILED
          ? t("again")
          : t("publish", { language: t(`languages.${language}`) })}
      </NeonButton>
      <TextButton disabled={disabled} onClick={() => setOpen("later")}>
        {t(scheduled ? "change" : "schedule")}
      </TextButton>
      {scheduled ? (
        <TextButton
          disabled={controls.pending}
          onClick={() => void controls.cancel()}
        >
          {t("cancel")}
        </TextButton>
      ) : null}
    </div>
  );
}
