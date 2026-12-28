"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { STAGE } from "../constants";
import { pictureOf } from "../lib/pictures";
import type { PictureNoticeProps } from "../types";
import { Notice } from "./notice";

/** The picture of the slide on the page was not made, though it should be there. */
export function PictureNotice({
  view,
  running,
  projectId,
  isStep,
}: Readonly<PictureNoticeProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.notices");
  if (running || pictureOf(view, view.current) !== "missing") {
    return null;
  }
  const finished = view.editing.server.stage === STAGE.FINISHED;
  return (
    <Notice urgent>
      <p>
        {t(finished ? "pictureGone" : "pictureMissing", {
          number: view.current,
        })}
      </p>
      {isStep || finished ? null : (
        <Link
          href={DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId)}
          className="inline-flex min-h-11 items-center text-neon-cyan underline underline-offset-4 lg:min-h-6"
        >
          {t("makePicture")}
        </Link>
      )}
    </Notice>
  );
}
