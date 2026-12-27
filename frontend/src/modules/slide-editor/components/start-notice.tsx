"use client";

import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { HELD_BY_A_CHECK, HELD_REASONS, PICTURES } from "../constants";
import type { StartNoticeProps } from "../types";
import { Notice, NOTICE_BUTTON } from "./notice";

const NO_DETAIL = "none";

/** The slides whose text sounds too little like the persona, with their scores. */
function LowVoice({
  pictures,
}: Readonly<Pick<StartNoticeProps, "pictures">>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictures");
  const locale = useLocale();
  if (pictures.low_voice.length === 0) {
    return null;
  }
  const slides = pictures.low_voice.map(({ slide_index, score }) =>
    t("lowVoiceSlide", { number: slide_index, score }),
  );
  const named = new Intl.ListFormat(locale).format(slides);
  return (
    <span className="font-semibold">{t("lowVoice", { slides: named })}</span>
  );
}

/** The pictures wait for a person: why, and how to have them made. */
export function StartNotice({
  pictures,
  start,
}: Readonly<StartNoticeProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictures");
  const held = pictures.state === PICTURES.HELD;
  const { reason, detail } = pictures;
  const known = reason !== null && HELD_REASONS.has(reason);
  const why = `reasons.${known ? reason : HELD_BY_A_CHECK}`;
  return (
    <Notice urgent={held || start.refused !== null}>
      <p className="min-w-0 basis-60 grow lg:max-w-[75ch]">
        {held ? t(why, { detail: detail || NO_DETAIL }) : t("asked")}{" "}
        {held ? <LowVoice pictures={pictures} /> : null}
      </p>
      <NeonButton
        className={NOTICE_BUTTON}
        loading={start.starting}
        disabled={start.starting}
        onClick={start.start}
      >
        {t(held ? "startAnyway" : "start")}
      </NeonButton>
      {start.refused ? (
        <p className="basis-full text-neon-amber">
          {t(`refused.${start.refused}`)}
        </p>
      ) : null}
    </Notice>
  );
}
