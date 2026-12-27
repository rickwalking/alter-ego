"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { FINISH_OUTCOMES, SAVE_STATUS, STAGE } from "../constants";
import { Notice, NOTICE_BUTTON } from "./notice";
import { VersionNotice } from "./version-notice";
import type {
  EditorNoticesProps,
  EditorPartProps,
  FilesNoticeProps,
  PictureNoticeProps,
  StateNoticesProps,
} from "../types";

/** A save that did not work, with what to do about it. */
function SaveNotice({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.notices");
  const { status, save, loadNewer } = view.editing;
  if (status === SAVE_STATUS.CONFLICT) {
    return (
      <Notice urgent>
        <p>{t("conflict")}</p>
        <NeonButton
          className={NOTICE_BUTTON}
          onClick={() => void loadNewer(false)}
        >
          {t("loadNewer")}
        </NeonButton>
        <NeonButton
          variant="outline"
          className={NOTICE_BUTTON}
          onClick={() => void loadNewer(true)}
        >
          {t("keepMine")}
        </NeonButton>
      </Notice>
    );
  }
  if (status !== SAVE_STATUS.FAILED) {
    return null;
  }
  return (
    <Notice urgent>
      <p>{t("notSaved")}</p>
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
    : DASHBOARD_ROUTES.CREATE_PUBLISH(projectId);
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

/** What the carousel does not let a person change, now or any more. */
function StateNotices({
  view,
  running,
}: Readonly<StateNoticesProps>): React.ReactElement {
  const t = useTranslations("slideEditor.notices");
  const { texts_final: final, stage } = view.editing.server;
  return (
    <>
      {final ? <Notice>{t("textsFinal")}</Notice> : null}
      {running ? <Notice>{t("running")}</Notice> : null}
      {!running && stage === STAGE.PICTURES ? (
        <Notice>{t("pictures")}</Notice>
      ) : null}
    </>
  );
}

/** The slide on the page has no picture: it comes later, or it was not made. */
function PictureNotice({
  view,
  running,
  projectId,
}: Readonly<PictureNoticeProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.notices");
  const missing = view.drawing?.withoutPicture.includes(view.current) ?? false;
  if (!missing || running) {
    return null;
  }
  if (view.editing.server.stage === STAGE.REVIEW) {
    return <Notice>{t("pictureLater")}</Notice>;
  }
  return (
    <Notice urgent>
      <p>{t("pictureMissing", { number: view.current })}</p>
      <Link
        href={DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId)}
        className="inline-flex min-h-11 items-center text-neon-cyan underline underline-offset-4 lg:min-h-6"
      >
        {t("makePicture")}
      </Link>
    </Notice>
  );
}

/** What a person has to know now: a run, a refusal, a conflict, new files. */
export function EditorNotices({
  view,
  projectId,
  running,
  filesPending,
  made,
  finish,
}: Readonly<EditorNoticesProps>): React.ReactElement {
  const t = useTranslations("slideEditor.notices");
  const tFinish = useTranslations("slideEditor.finish");
  const { server, refused } = view.editing;
  const [held] = refused;
  return (
    <>
      <SaveNotice view={view} />
      <VersionNotice view={view} />
      <StateNotices view={view} running={running} />
      <PictureNotice view={view} running={running} projectId={projectId} />
      {held ? (
        <Notice urgent>
          {t("refused", { number: held.slide_index ?? view.current })}
        </Notice>
      ) : null}
      {finish.refused ? (
        <Notice urgent>{tFinish(finish.refused)}</Notice>
      ) : null}
      {finish.finishing ? <Notice>{t("finishing")}</Notice> : null}
      {filesPending && !finish.finishing ? (
        <Notice>{t("filesPending")}</Notice>
      ) : null}
      {made && !server.changed ? (
        <FilesNotice made={made} projectId={projectId} />
      ) : null}
    </>
  );
}
