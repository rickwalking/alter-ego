"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { HELD_BY_A_CHECK, HELD_REASONS, PICTURES } from "../constants";
import { useIssueText } from "../hooks/use-issue-text";
import { holdsOf, openFinding } from "../lib/holds";
import type {
  HeldSlidesProps,
  Holds,
  LowVoiceProps,
  StartButtonProps,
  StartNoticeProps,
} from "../types-holds";
import { Notice, NOTICE_BUTTON } from "./notice";
import { SlideLink } from "./slide-link";

const NO_DETAIL = "none";
const BY_QUALITY = "quality";

/** The slides whose text sounds too little like the persona, with their scores. */
function LowVoice({
  view,
  pictures,
}: Readonly<LowVoiceProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictures");
  if (pictures.low_voice.length === 0) {
    return null;
  }
  return (
    <p className="flex basis-full flex-wrap items-center gap-x-3">
      {t("lowVoice")}
      {pictures.low_voice.map(({ slide_index: slide, score }) => (
        <SlideLink key={slide} onOpen={() => view.show(slide)}>
          {t("lowVoiceSlide", { number: slide, score })}
        </SlideLink>
      ))}
    </p>
  );
}

/** Each slide that holds the pictures, what is wrong there, and the way to it. */
function HeldSlides({
  view,
  findings,
}: Readonly<HeldSlidesProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictures");
  const textOf = useIssueText();
  return (
    <ul className="basis-full">
      {findings.map((issue) => (
        <li
          key={issue.slide_index}
          className="flex flex-wrap items-center gap-x-2"
        >
          {issue.slide_index === null ? null : (
            <SlideLink onOpen={() => openFinding(view, issue)}>
              {t("heldSlide", { number: issue.slide_index })}
            </SlideLink>
          )}
          <span>{textOf(issue)}</span>
        </li>
      ))}
    </ul>
  );
}

/** The message that says why the pictures wait. */
function reasonKey(
  { state, reason }: StartNoticeProps["pictures"],
  { findings, voice, changed }: Holds,
): string {
  if (findings.length > 0 && !voice) {
    return "fixFirst";
  }
  if (state !== PICTURES.HELD) {
    return "asked";
  }
  if (reason === BY_QUALITY && changed) {
    return "fixed";
  }
  const known = reason !== null && HELD_REASONS.has(reason);
  return `reasons.${known ? reason : HELD_BY_A_CHECK}`;
}

/** Has the pictures made, as the slides are or as they were changed. */
function StartButton({
  start,
  isAnyway,
}: Readonly<StartButtonProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictures");
  return (
    <NeonButton
      className={NOTICE_BUTTON}
      loading={start.starting}
      disabled={start.starting}
      onClick={start.start}
    >
      {t(isAnyway ? "startAnyway" : "start")}
    </NeonButton>
  );
}

/** The pictures wait for a person: why, what to fix, and how to have them made. */
export function StartNotice({
  view,
  pictures,
  start,
}: Readonly<StartNoticeProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictures");
  const holds = holdsOf(view.editing, pictures);
  const { findings, voice, changed } = holds;
  const held = pictures.state === PICTURES.HELD;
  const canStart = findings.length === 0 && !voice;
  return (
    <Notice urgent={held || !canStart || start.refused !== null}>
      <p className="min-w-0 basis-60 grow lg:max-w-[75ch]">
        {t(reasonKey(pictures, holds), {
          detail: pictures.detail || NO_DETAIL,
        })}
      </p>
      {canStart ? (
        <StartButton start={start} isAnyway={held && !changed} />
      ) : null}
      {held ? <LowVoice view={view} pictures={pictures} /> : null}
      {findings.length > 0 ? (
        <HeldSlides view={view} findings={findings} />
      ) : null}
      {start.refused ? (
        <p className="basis-full text-neon-amber">
          {t(`refused.${start.refused}`)}
        </p>
      ) : null}
    </Notice>
  );
}
