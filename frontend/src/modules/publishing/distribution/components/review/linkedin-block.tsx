"use client";

import { useTranslations } from "next-intl";
import { useLinkedIn } from "@/modules/publishing/distribution/hooks/use-linkedin";
import { linkedinInvalid } from "@/modules/publishing/distribution/lib/copy-limits";
import { ChannelBlock } from "./channel-block";
import { LinkedInByHand } from "./linkedin-by-hand";
import { LinkedInDirect } from "./linkedin-direct";
import type { LinkedInBlockProps } from "./types";

/** Publish on the connected profile. The steps by hand are always the way out. */
export function LinkedInBlock({
  projectId,
  mayPublish,
  ...byHand
}: Readonly<LinkedInBlockProps>): React.ReactElement {
  const t = useTranslations("reviewPage.linkedin");
  const { text, language, unsaved } = byHand;
  const controls = useLinkedIn(projectId, language);
  const direct = mayPublish && controls.standing?.offered === true;
  const over = linkedinInvalid(text);
  return (
    <ChannelBlock title={t("title")} hint={t(direct ? "hintDirect" : "hint")}>
      {direct ? (
        <>
          <LinkedInDirect
            key={language}
            controls={controls}
            text={text}
            language={language}
            closed={unsaved || over || text.length === 0}
          />
          <details className="space-y-2.5 text-sm">
            <summary className="cursor-pointer text-text-muted">
              {t("byHand")}
            </summary>
            <LinkedInByHand {...byHand} />
          </details>
        </>
      ) : (
        <LinkedInByHand {...byHand} />
      )}
      {over ? <p className="text-sm text-neon-red">{t("overLimit")}</p> : null}
    </ChannelBlock>
  );
}
