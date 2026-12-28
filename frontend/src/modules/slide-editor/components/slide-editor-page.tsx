"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { cn } from "@/lib/utils";
import { REFUSAL_CODES } from "../constants";
import { useSlideEditorQuery } from "../hooks/use-slide-queries";
import { refusalOf } from "../lib/refusal";
import type {
  EditorUnavailableProps,
  FilesMade,
  OpenedEditor,
  SlideEditorPageProps,
} from "../types";
import { SlideEditor } from "./slide-editor";

function EditorUnavailable({
  projectId,
  notReady,
  onRetry,
}: Readonly<EditorUnavailableProps>): React.ReactElement {
  const t = useTranslations("slideEditor.open");
  return (
    <div role="alert" className="m-auto max-w-md p-6 text-center">
      <p>{t(notReady ? "notReady" : "failed")}</p>
      <div className="mt-4 flex flex-wrap justify-center gap-4">
        {notReady ? null : (
          <NeonButton onClick={onRetry}>{t("retry")}</NeonButton>
        )}
        <Link
          href={DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId)}
          className="inline-flex min-h-10 items-center text-neon-cyan underline underline-offset-4"
        >
          {t("back")}
        </Link>
      </div>
    </div>
  );
}

/** Opens the slides of a carousel to edit them as they look. */
export function SlideEditorPage({
  projectId,
  fontClassName,
  step,
}: Readonly<SlideEditorPageProps>): React.ReactElement {
  const t = useTranslations("slideEditor.open");
  const { data, error, refetch } = useSlideEditorQuery(projectId);
  const [opened, setOpened] = useState<OpenedEditor>({
    times: 0,
    made: null,
  });
  const ask = useCallback(() => void refetch(), [refetch]);
  const reload = useCallback(
    (made: FilesMade | null): void => {
      void refetch().then(() =>
        setOpened(({ times }) => ({ times: times + 1, made })),
      );
    },
    [refetch],
  );
  return (
    <div
      className={cn(
        "flex flex-col",
        step ? "h-full" : "min-h-[100dvh]",
        fontClassName,
      )}
    >
      <div className="flex min-h-0 flex-1 flex-col font-sans">
        {data ? (
          <SlideEditor
            key={opened.times}
            projectId={projectId}
            initial={data}
            running={data.running}
            pictures={data.pictures}
            step={step}
            filesPending={data.files_pending}
            files={data.files}
            made={opened.made}
            onBusy={ask}
            onReload={reload}
          />
        ) : null}
        {!data && error ? (
          <EditorUnavailable
            projectId={projectId}
            notReady={refusalOf(error)?.code === REFUSAL_CODES.NOT_READY}
            onRetry={ask}
          />
        ) : null}
        {!data && !error ? (
          <div role="status" className="m-auto">
            <NeonSpinner />
            <span className="sr-only">{t("loading")}</span>
          </div>
        ) : null}
      </div>
    </div>
  );
}
