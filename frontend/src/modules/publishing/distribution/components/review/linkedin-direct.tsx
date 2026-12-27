"use client";

import { useTranslations } from "next-intl";
import { isLinkedInUnderWay } from "@/modules/publishing/distribution/hooks/use-linkedin";
import { LINKEDIN_STATE } from "@/schemas/linkedin";
import { ChannelStatus, TextButton } from "./channel-block";
import { LinkedInActions } from "./linkedin-actions";
import { LinkedInProfile, LinkedInStatus } from "./linkedin-standing";
import type { LinkedInDirectProps } from "./types";

/** Publishing on the connected profile. */
export function LinkedInDirect(
  props: Readonly<LinkedInDirectProps>,
): React.ReactElement | null {
  const t = useTranslations("reviewPage.linkedin");
  const { controls } = props;
  if (!controls.standing) {
    return null;
  }
  const { connection, post } = controls.standing;
  const usable = connection !== null && !connection.ended;
  const over =
    post.state === LINKEDIN_STATE.PUBLISHED || isLinkedInUnderWay(post);
  return (
    <>
      <LinkedInStatus post={post} />
      {usable && !over ? (
        <LinkedInActions {...props} name={connection.name} />
      ) : null}
      {!usable && !over && post.state === LINKEDIN_STATE.SCHEDULED ? (
        <TextButton
          disabled={controls.pending}
          onClick={() => void controls.cancel()}
        >
          {t("cancel")}
        </TextButton>
      ) : null}
      {controls.problem ? (
        <ChannelStatus tone="bad">
          {t(`problems.${controls.problem}`)}
        </ChannelStatus>
      ) : null}
      <LinkedInProfile controls={controls} />
    </>
  );
}
