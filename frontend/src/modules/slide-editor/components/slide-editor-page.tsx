"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { cn } from "@/lib/utils";
import { REFUSAL_CODES } from "../constants";
import { useCurrentSlides } from "../hooks/use-slide-queries";
import { refusalOf } from "../lib/refusal";
import type {
  EditorUnavailableProps,
  FilesMade,
  OpenedEditor,
  PlaceSeen,
  SlideEditorPageProps,
} from "../types";
import { EditorSkeleton } from "./editor-skeleton";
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

/** Reads the slides again when the page around the editor says the carousel moved. */
function useReadAtTurn(turn: string | undefined, read: () => void): void {
  const seen = useRef(turn);
  useEffect(() => {
    if (seen.current !== turn) {
      seen.current = turn;
      read();
    }
  }, [turn, read]);
}

/** Opens the slides of a carousel to edit them as they look. */
export function SlideEditorPage({
  projectId,
  fontClassName,
  step,
}: Readonly<SlideEditorPageProps>): React.ReactElement {
  const { data, error, refetch } = useCurrentSlides(projectId);
  const [opened, setOpened] = useState<OpenedEditor>({
    times: 0,
    made: null,
    place: null,
  });
  const seen = useRef<PlaceSeen | null>(null);
  const keepPlace = useCallback((place: PlaceSeen): void => {
    seen.current = place;
  }, []);
  const ask = useCallback(() => void refetch(), [refetch]);
  useReadAtTurn(step?.turn, ask);
  const reload = useCallback(
    (made: FilesMade | null): void => {
      void refetch().then(() =>
        setOpened(({ times }) => ({
          times: times + 1,
          made,
          place: seen.current,
        })),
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
            place={opened.place}
            onPlace={keepPlace}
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
          <EditorSkeleton isStep={step !== undefined} />
        ) : null}
      </div>
    </div>
  );
}
