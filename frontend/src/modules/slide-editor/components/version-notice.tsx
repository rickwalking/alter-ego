"use client";

import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { STAGE } from "../constants";
import type { EditorPartProps } from "../types";
import { Notice, NOTICE_BUTTON } from "./notice";

/** The version on the page, to put it back or go on with the work. */
export function VersionNotice({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.versions");
  const locale = useLocale();
  const { version, editing } = view;
  if (!version) {
    return null;
  }
  const when = new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(version.saved_at));
  return (
    <Notice>
      <p>{t("seeing", { when })}</p>
      <NeonButton
        className={NOTICE_BUTTON}
        disabled={
          editing.server.running || editing.server.stage === STAGE.PICTURES
        }
        onClick={() => {
          editing.putBack(version.slides);
          view.seeVersion(null);
        }}
      >
        {t("putBack")}
      </NeonButton>
      <NeonButton
        variant="outline"
        className={NOTICE_BUTTON}
        onClick={() => view.seeVersion(null)}
      >
        {t("closeVersion")}
      </NeonButton>
    </Notice>
  );
}
