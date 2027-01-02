"use client";

import { useEffect, useRef, useState } from "react";
import { STILL_WHEN_ASKED } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";
import { SAVE_STATUS } from "../constants";
import { useEditorView } from "../hooks/use-editor-view";
import { useFinish } from "../hooks/use-finish";
import { useSlideEditing } from "../hooks/use-slide-editing";
import { useStartPictures } from "../hooks/use-start-pictures";
import { NONE_DRAWN } from "../lib/pictures";
import type { FilesMade, SlideEditing, SlideEditorProps } from "../types";
import { EditorNotices } from "./editor-notices";
import { EditorTopBar } from "./editor-top-bar";
import { SidePanel } from "./side-panel";
import { SlideRail } from "./slide-rail";
import { SlideStage } from "./slide-stage";

/**
 * After a run the slides open again, and also when they are others than the ones on the
 * page though no run was seen. A change that waited is saved first.
 */
function useNewSlides(
  { running, initial }: Pick<SlideEditorProps, "running" | "initial">,
  editing: SlideEditing,
  onReload: (made: FilesMade | null) => void,
): void {
  const before = useRef({ running, read: initial.based_on });
  const { status, save } = editing;
  const read = initial.based_on;
  const onPage = editing.server.based_on;
  useEffect(() => {
    const ended = before.current.running && !running;
    const isOther = read !== before.current.read && read !== onPage;
    before.current = { running, read: running ? before.current.read : read };
    if (running || !(ended || isOther)) {
      return;
    }
    if (status === SAVE_STATUS.SAVED) {
      onReload(null);
    } else {
      void save();
    }
  }, [running, read, onPage, status, save, onReload]);
}

/** Tells the page around the editor when a run or the pictures got further. */
function useTellMoves(
  { running, pictures }: Pick<SlideEditorProps, "running" | "pictures">,
  onMoved: (() => void) | undefined,
): void {
  const place = `${String(running)}:${pictures?.state ?? ""}`;
  const told = useRef(place);
  useEffect(() => {
    if (told.current !== place) {
      told.current = place;
      onMoved?.();
    }
  }, [place, onMoved]);
}

/** The slides as they look, to be changed, approved and finished. */
export function SlideEditor({
  projectId,
  initial,
  running,
  pictures,
  step,
  filesPending,
  files,
  made,
  place,
  onPlace,
  onBusy,
  onReload,
}: Readonly<SlideEditorProps>): React.ReactElement {
  const [pixels, setPixels] = useState<number | null>(null);
  const editing = useSlideEditing({ projectId, initial, onBusy });
  const [locked, setLocked] = useState(false);
  const view = useEditorView({
    projectId,
    editing,
    start: place,
    readOnly: running || locked,
    pictures,
    beingDrawn: step?.drawing ?? NONE_DRAWN,
    work: { running, finishing: locked, files },
  });
  const finish = useFinish({
    projectId,
    editing,
    running,
    pictures,
    filesPending,
    onBusy,
    onDecided: step?.onDecided,
    onReload,
    show: view.show,
  });
  const start = useStartPictures({
    projectId,
    editing,
    onBusy,
    onDecided: step?.onDecided,
  });
  const isStep = step !== undefined;
  const { current, language } = view;
  useEffect(
    () => onPlace({ slide: current, language }),
    [current, language, onPlace],
  );
  useNewSlides({ running, initial }, editing, onReload);
  useTellMoves({ running, pictures }, step?.onDecided);
  if (locked !== finish.finishing) {
    setLocked(finish.finishing);
  }
  return (
    <div
      className={cn(
        "flex flex-col bg-bg-deep text-text-primary",
        isStep ? "min-h-0 flex-1" : "h-[100dvh]",
        STILL_WHEN_ASKED,
      )}
    >
      <EditorTopBar
        view={view}
        projectId={projectId}
        finish={finish}
        isStep={isStep}
      />
      <EditorNotices
        view={view}
        projectId={projectId}
        running={running}
        files={files}
        made={made}
        finish={finish}
        start={start}
        isStep={isStep}
      />
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <SlideRail view={view} />
        <SlideStage view={view} status={step?.status} onMeasured={setPixels} />
        <SidePanel view={view} pixels={pixels} />
      </div>
    </div>
  );
}
