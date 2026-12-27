"use client";

import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { formatLocaleDate } from "@/lib/locale-format";
import { isLinkedInUnderWay } from "@/modules/publishing/distribution/hooks/use-linkedin";
import { linkedinProblem } from "@/modules/publishing/distribution/lib/linkedin-problem";
import { formatScheduledAt } from "@/modules/publishing/distribution/lib/schedule-time";
import { LINKEDIN_STATE } from "@/schemas/linkedin";
import { ChannelLink, ChannelStatus, TextButton } from "./channel-block";
import type { LinkedInProfileProps, LinkedInStatusProps } from "./types";

/** The connected profile, or the way to connect one. */
export function LinkedInProfile({
  controls,
}: Readonly<LinkedInProfileProps>): React.ReactElement {
  const t = useTranslations("reviewPage.linkedin");
  const locale = useLocale();
  const { pending, connect, disconnect } = controls;
  const connection = controls.standing?.connection;
  if (!connection) {
    return (
      <div className="space-y-1.5">
        <NeonButton loading={pending} onClick={() => void connect()}>
          {t("connect")}
        </NeonButton>
        <p className="text-sm text-text-muted">{t("connectNote")}</p>
      </div>
    );
  }
  const { name } = connection;
  const again = connection.ended || connection.ends_soon;
  const soon = connection.ended ? "ended" : "endsSoon";
  const date = formatLocaleDate(connection.ends_at, locale);
  return (
    <div className="space-y-1.5">
      <p
        className={
          again ? "text-sm text-neon-amber" : "text-sm text-text-muted"
        }
      >
        {t(again ? soon : "connectedAs", { name, date })}
      </p>
      <div className="flex flex-wrap gap-4">
        {again ? (
          <TextButton disabled={pending} onClick={() => void connect()}>
            {t("connectAgain")}
          </TextButton>
        ) : null}
        <TextButton disabled={pending} onClick={() => void disconnect()}>
          {t("disconnect")}
        </TextButton>
      </div>
    </div>
  );
}

/** Published, on its way, scheduled, refused, or nobody knows. */
export function LinkedInStatus({
  post,
}: Readonly<LinkedInStatusProps>): React.ReactElement | null {
  const t = useTranslations("reviewPage.linkedin");
  const locale = useLocale();
  if (post.state === LINKEDIN_STATE.PUBLISHED) {
    return (
      <>
        <ChannelStatus tone="good">{t("published")}</ChannelStatus>
        {post.address ? (
          <ChannelLink href={post.address}>{t("seePost")}</ChannelLink>
        ) : null}
      </>
    );
  }
  if (isLinkedInUnderWay(post)) {
    return <ChannelStatus tone="plain">{t("publishing")}</ChannelStatus>;
  }
  if (post.state === LINKEDIN_STATE.SCHEDULED && post.scheduled_at) {
    const when = formatScheduledAt(post.scheduled_at, locale);
    return (
      <ChannelStatus tone="good">{t("scheduled", { when })}</ChannelStatus>
    );
  }
  if (post.state === LINKEDIN_STATE.UNKNOWN) {
    return <ChannelStatus tone="bad">{t("unknown")}</ChannelStatus>;
  }
  if (post.state !== LINKEDIN_STATE.FAILED) {
    return null;
  }
  const reason = t(`problems.${linkedinProblem(post.problem)}`);
  return <ChannelStatus tone="bad">{t("notPosted", { reason })}</ChannelStatus>;
}
