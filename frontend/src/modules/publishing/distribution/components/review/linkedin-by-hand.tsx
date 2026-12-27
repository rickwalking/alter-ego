"use client";

import { useTranslations } from "next-intl";
import { linkedinInvalid } from "@/modules/publishing/distribution/lib/copy-limits";
import { CopyTextButton } from "../copy-text-button";
import { ChannelLink } from "./channel-block";
import type { LinkedInByHandProps } from "./types";

const COMPOSE_URL = "https://www.linkedin.com/feed/?shareActive=true";

/** The three steps by hand: the text, the PDF, and the place to post. */
export function LinkedInByHand({
  text,
  language,
  pdfHref,
  unsaved,
}: Readonly<LinkedInByHandProps>): React.ReactElement {
  const t = useTranslations("reviewPage.linkedin");
  const shown = language.toUpperCase();
  return (
    <ol className="list-decimal space-y-2 pl-5 text-sm marker:text-text-muted">
      <li>
        <CopyTextButton
          text={text}
          label={t("copy", { language: shown })}
          disabled={unsaved || linkedinInvalid(text) || text.length === 0}
        />
      </li>
      <li>
        <ChannelLink href={pdfHref}>
          {t("pdf", { language: shown })}
        </ChannelLink>
      </li>
      <li>
        <ChannelLink href={COMPOSE_URL}>{t("open")}</ChannelLink> {t("attach")}
      </li>
    </ol>
  );
}
