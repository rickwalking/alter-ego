"use client";

import Link from "next/link";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { FINISH_OUTCOMES, SAVE_STATUS } from "../constants";
import { areWaiting } from "../lib/pictures";
import { withoutPublished } from "../lib/slides";
import { Notice, NOTICE_BUTTON } from "./notice";
import { PictureNotice } from "./picture-notice";
import { StartNotice } from "./start-notice";
import { VersionNotice } from "./version-notice";
import type {
  EditorNoticesProps,
  EditorPartProps,
  FilesNoticeProps,
  FinishNoticesProps,
  StateNoticesProps,
} from "../types";

/** Someone else saved first: their slides, or the own changes on top of them. */
function ConflictNotice({
  view,
}: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.notices");
  const [asked, setAsked] = useState<"newer" | "mine" | null>(null);
  const load = async (wanted: "newer" | "mine"): Promise<void> => {
    setAsked(wanted);
    await view.editing.loadNewer(wanted === "mine");
    setAsked(null);
  };
  return (
    <Notice urgent>
      <p>{t("conflict")}</p>
      <NeonButton
        className={NOTICE_BUTTON}
        loading={asked === "newer"}
        disabled={asked !== null}
        onClick={() => void load("newer")}
      >
        {t("loadNewer")}
      </NeonButton>
      <NeonButton
        variant="outline"
        className={NOTICE_BUTTON}
        loading={asked === "mine"}
        disabled={asked !== null}
        onClick={() => void load("mine")}
      >
        {t("keepMine")}
      </NeonButton>
    </Notice>
  );
}

/** A save that did not work, with what to do about it. */
function SaveNotice({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.notices");
  const { status, save } = view.editing;
  if (status === SAVE_STATUS.CONFLICT) {
    return <ConflictNotice view={view} />;
  }
  const withoutFont = status === SAVE_STATUS.WITHOUT_FONT;
  if (status !== SAVE_STATUS.FAILED && !withoutFont) {
    return null;
  }
  return (
    <Notice urgent>
      <p>{t(withoutFont ? "notSavedFont" : "notSaved")}</p>
      <NeonButton className={NOTICE_BUTTON} onClick={() => void save()}>
        {t("saveAgain")}
      </NeonButton>
    </Notice>
  );
}

/** The new files are ready, or wait for an approval of the new texts. */
function FilesNotice({
  made,
  projectId,
}: Readonly<FilesNoticeProps>): React.ReactElement {
  const t = useTranslations("slideEditor.notices");
  const waits = made === FINISH_OUTCOMES.APPROVAL_NEEDED;
  const href = waits
    ? DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId)
    : DASHBOARD_ROUTES.CREATE_REVIEW(projectId);
  return (
    <Notice urgent={waits}>
      <p>{t(waits ? "approvalNeeded" : "filesMade")}</p>
      <Link
        href={href}
        className="inline-flex min-h-11 items-center text-neon-cyan underline underline-offset-4 lg:min-h-6"
      >
        {t(waits ? "approveAgain" : "seeFiles")}
      </Link>
    </Notice>
  );
}

/** Published texts stay; what was changed in them before can be taken back. */
function PublishedNotice({
  view: { editing },
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.notices");
  const { server, slides, putPublishedBack } = editing;
  if (!server.texts_final) {
    return null;
  }
  const changed = withoutPublished(server, slides);
  if (changed.length === 0) {
    return <Notice>{t("textsFinal")}</Notice>;
  }
  return (
    <Notice urgent>
      <p>
        {t("publishedChanged", {
          count: changed.length,
          slides: changed.join(", "),
        })}
      </p>
      <NeonButton className={NOTICE_BUTTON} onClick={putPublishedBack}>
        {t("putPublishedBack")}
      </NeonButton>
    </Notice>
  );
}

/** What the carousel does not let a person change, now or any more. */
function StateNotices({
  view,
  running,
}: Readonly<StateNoticesProps>): React.ReactElement {
  const t = useTranslations("slideEditor.notices");
  const { on_instagram: posted } = view.editing.server;
  return (
    <>
      <PublishedNotice view={view} />
      {posted ? <Notice>{t("onInstagram")}</Notice> : null}
      {running ? <Notice>{t("running")}</Notice> : null}
    </>
  );
}

/** What a save or a finish refused, and what the finish still does. */
function FinishNotices({
  view,
  finish,
  files,
}: Readonly<FinishNoticesProps>): React.ReactElement {
  const t = useTranslations("slideEditor.notices");
  const tFinish = useTranslations("slideEditor.finish");
  const [held] = view.editing.refused;
  return (
    <>
      {held ? (
        <Notice urgent>
          {t(finish.finished ? "notSavedYet" : "refused", {
            number: held.slide_index ?? view.current,
          })}
        </Notice>
      ) : null}
      {finish.refused ? (
        <Notice urgent>{tFinish(finish.refused)}</Notice>
      ) : null}
      {finish.finishing ? <Notice>{t("finishing")}</Notice> : null}
      {files && files !== "ready" && !finish.finishing ? (
        <Notice>{t(`files.${files}`)}</Notice>
      ) : null}
    </>
  );
}

/** What a person has to know now: a run, a refusal, a conflict, new files. */
export function EditorNotices({
  view,
  projectId,
  running,
  files,
  made,
  finish,
  start,
  isStep,
}: Readonly<EditorNoticesProps>): React.ReactElement {
  const { pictures } = view;
  return (
    <>
      <SaveNotice view={view} />
      <VersionNotice view={view} />
      <StateNotices view={view} running={running} />
      {pictures && areWaiting(pictures) && !running ? (
        <StartNotice view={view} pictures={pictures} start={start} />
      ) : null}
      <PictureNotice
        view={view}
        running={running}
        projectId={projectId}
        isStep={isStep}
      />
      <FinishNotices view={view} finish={finish} files={files} />
      {made && !view.editing.server.changed ? (
        <FilesNotice made={made} projectId={projectId} />
      ) : null}
    </>
  );
}
