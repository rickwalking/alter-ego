"use client";

import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { POST_STATE } from "@/modules/publishing/distribution/constants";
import { useInstagramPublish } from "@/modules/publishing/distribution/hooks/use-instagram-publish";
import { useInstagramSchedule } from "@/modules/publishing/distribution/hooks/use-instagram-schedule";
import { captionInvalid } from "@/modules/publishing/distribution/lib/copy-limits";
import { formatScheduledAt } from "@/modules/publishing/distribution/lib/schedule-time";
import { InstagramScheduleSection } from "../instagram-schedule-section";
import { ChannelBlock, ChannelLink, ChannelStatus } from "./channel-block";
import type { InstagramBlockProps, InstagramStatusProps } from "./types";

/** Published, on its way, failed or scheduled. */
function InstagramStatus({
  schedule,
  result,
}: Readonly<InstagramStatusProps>): React.ReactElement | null {
  const t = useTranslations("reviewPage.instagram");
  const locale = useLocale();
  const { post, scheduledAt } = schedule;
  if (post.state === POST_STATE.PUBLISHED) {
    return (
      <>
        <ChannelStatus tone="good">{t("published")}</ChannelStatus>
        {post.permalink ? (
          <ChannelLink href={post.permalink}>{t("seePost")}</ChannelLink>
        ) : null}
      </>
    );
  }
  if (result.status !== "idle") {
    return (
      <ChannelStatus tone={result.status === "error" ? "bad" : "good"}>
        {result.message}
      </ChannelStatus>
    );
  }
  if (post.state === POST_STATE.PUBLISHING) {
    return <ChannelStatus tone="plain">{t("publishing")}</ChannelStatus>;
  }
  if (scheduledAt) {
    const when = formatScheduledAt(scheduledAt, locale);
    return (
      <ChannelStatus tone="good">{t("scheduled", { when })}</ChannelStatus>
    );
  }
  return post.state === POST_STATE.FAILED ? (
    <ChannelStatus tone="bad">{t("failed")}</ChannelStatus>
  ) : null;
}

/** Publish the caption and the slides on Instagram, now or at a time. */
export function InstagramBlock({
  projectId,
  caption,
  slideCount,
  unsaved,
  onPublished,
}: Readonly<InstagramBlockProps>): React.ReactElement {
  const t = useTranslations("reviewPage.instagram");
  const schedule = useInstagramSchedule(projectId);
  const { result, isPublishing, publish } = useInstagramPublish(
    projectId,
    onPublished,
  );
  const { state } = schedule.post;
  const failed = result.status === "error" || state === POST_STATE.FAILED;
  const done =
    state === POST_STATE.PUBLISHED ||
    state === POST_STATE.PUBLISHING ||
    result.status === "success";
  const closed =
    isPublishing || unsaved || caption.length === 0 || captionInvalid(caption);
  return (
    <ChannelBlock title={t("title")} hint={t("hint", { count: slideCount })}>
      <InstagramStatus schedule={schedule} result={result} />
      {done ? null : (
        <InstagramScheduleSection controls={schedule} blocked={closed}>
          <NeonButton
            disabled={closed}
            loading={isPublishing}
            onClick={() => void publish(caption)}
          >
            {t(failed ? "again" : "publishNow")}
          </NeonButton>
        </InstagramScheduleSection>
      )}
      {captionInvalid(caption) ? (
        <p className="text-sm text-neon-red">{t("overLimit")}</p>
      ) : null}
    </ChannelBlock>
  );
}
