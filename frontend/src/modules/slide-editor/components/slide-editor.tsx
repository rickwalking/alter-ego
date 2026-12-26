"use client";

import { useEffect, useRef, useState } from "react";
import { SAVE_STATUS, STAGE } from "../constants";
import { useEditorView } from "../hooks/use-editor-view";
import { useFinish } from "../hooks/use-finish";
import { useSlideEditing } from "../hooks/use-slide-editing";
import type { FilesMade, SlideEditing, SlideEditorProps } from "../types";
import { EditorNotices } from "./editor-notices";
import { EditorTopBar } from "./editor-top-bar";
import { SidePanel } from "./side-panel";
import { SlideRail } from "./slide-rail";
import { SlideStage } from "./slide-stage";

/** After a run the slides open again; a change that waited is saved first. */
function useRunEnd(
  running: boolean,
  editing: SlideEditing,
  onReload: (made: FilesMade | null) => void,
): void {
  const before = useRef(running);
  const { status, save } = editing;
  useEffect(() => {
    const ended = before.current && !running;
    before.current = running;
    if (!ended) {
      return;
    }
    if (status === SAVE_STATUS.SAVED) {
      onReload(null);
    } else {
      void save();
    }
  }, [running, status, save, onReload]);
}

/** The slides as they look, to be changed, approved and finished. */
export function SlideEditor({
  projectId,
  initial,
  running,
  filesPending,
  made,
  onBusy,
  onReload,
}: Readonly<SlideEditorProps>): React.ReactElement {
  const [pixels, setPixels] = useState<number | null>(null);
  const editing = useSlideEditing({ projectId, initial, onBusy });
  const pictures = editing.server.stage === STAGE.PICTURES;
  const [locked, setLocked] = useState(false);
  const view = useEditorView({
    projectId,
    editing,
    readOnly: running || pictures || locked,
  });
  const finish = useFinish({
    projectId,
    editing,
    running,
    filesPending,
    onBusy,
    onReload,
    show: view.show,
  });
  useRunEnd(running, editing, onReload);
  if (locked !== finish.finishing) {
    setLocked(finish.finishing);
  }
  return (
    <div className="flex h-[100dvh] flex-col bg-bg-deep text-text-primary">
      <EditorTopBar view={view} projectId={projectId} finish={finish} />
      <EditorNotices
        view={view}
        projectId={projectId}
        running={running}
        filesPending={filesPending}
        made={made}
        finish={finish}
      />
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <SlideRail view={view} />
        <SlideStage view={view} onMeasured={setPixels} />
        <SidePanel view={view} pixels={pixels} />
      </div>
    </div>
  );
}
