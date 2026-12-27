"use client";

import { useTranslations } from "next-intl";
import { linkedinInvalid } from "@/modules/publishing/distribution/lib/copy-limits";
import { CopyTextButton } from "../copy-text-button";
import { ChannelBlock, ChannelLink } from "./channel-block";
import type { LinkedInBlockProps } from "./types";

const COMPOSE_URL = "https://www.linkedin.com/feed/?shareActive=true";

/** LinkedIn takes the carousel by hand: the text, the PDF, and the place to post. */
export function LinkedInBlock({
  text,
  language,
  pdfHref,
  unsaved,
}: Readonly<LinkedInBlockProps>): React.ReactElement {
  const t = useTranslations("reviewPage.linkedin");
  const over = linkedinInvalid(text);
  const shown = language.toUpperCase();
  return (
    <ChannelBlock title={t("title")} hint={t("hint")}>
      <ol className="list-decimal space-y-2 pl-5 text-sm marker:text-text-muted">
        <li>
          <CopyTextButton
            text={text}
            label={t("copy", { language: shown })}
            disabled={unsaved || over || text.length === 0}
          />
        </li>
        <li>
          <ChannelLink href={pdfHref}>
            {t("pdf", { language: shown })}
          </ChannelLink>
        </li>
        <li>
          <ChannelLink href={COMPOSE_URL}>{t("open")}</ChannelLink>{" "}
          {t("attach")}
        </li>
      </ol>
      {over ? <p className="text-sm text-neon-red">{t("overLimit")}</p> : null}
    </ChannelBlock>
  );
}
