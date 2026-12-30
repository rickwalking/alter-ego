"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { stripInlineMarkup } from "@/lib/carousel-display-title";
import { cn } from "@/lib/utils";
import { NOT_SAVED, SAVE_STATUS } from "../constants";
import type {
  EditorPartProps,
  EditorTopBarProps,
  FinishControls,
  SaveStatus,
} from "../types";
import type { SaveSignProps } from "../types-parts";
import { useSteadyStatus } from "../hooks/use-steady-status";
import { BackLink } from "./back-link";
import { SaveSign } from "./save-sign";
import { SteadyWords } from "./steady-words";
import { VersionsMenu } from "./versions-menu";

const PROGRESS_ID = "slide-editor-progress";
/** The spinner takes the room of the padding, so the button keeps its width. */
const AT_WORK = "px-1 [&_svg]:text-bg-deep!";
const BAR_BUTTON = "h-11 px-2 max-lg:order-1 lg:h-10 lg:px-3";

function UndoButtons({ view }: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.bar");
  const { editing, readOnly, undo, redo } = view;
  return (
    <>
      <NeonButton
        variant="ghost"
        className={BAR_BUTTON}
        aria-keyshortcuts="Control+Z Meta+Z"
        disabled={readOnly || !editing.canUndo}
        onClick={undo}
      >
        {t("undo")}
      </NeonButton>
      <NeonButton
        variant="ghost"
        className={BAR_BUTTON}
        aria-keyshortcuts="Control+Shift+Z Meta+Shift+Z Control+Y"
        disabled={readOnly || !editing.canRedo}
        onClick={redo}
      >
        {t("redo")}
      </NeonButton>
    </>
  );
}

function LanguageChoice({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.bar");
  const { languages } = view.editing.server;
  if (languages.length < 2) {
    return null;
  }
  return (
    <div
      role="group"
      aria-label={t("language")}
      className="flex overflow-hidden rounded-md border border-[var(--color-neon-card-border)]"
    >
      {languages.map((language) => (
        <button
          key={language}
          type="button"
          aria-pressed={language === view.language}
          className={cn(
            "h-11 min-w-10 px-2 text-sm uppercase lg:h-9",
            language === view.language
              ? "bg-neon-cyan-dim font-semibold text-neon-cyan"
              : "text-text-primary",
          )}
          onClick={() => view.setLanguage(language)}
        >
          {language}
        </button>
      ))}
    </div>
  );
}

/** A finished carousel is saved; before that, its review goes on. */
function barTexts(
  { finished, unchanged }: FinishControls,
  status: SaveStatus,
): Record<"button" | "short" | "progress", string> & SaveSignProps {
  if (!finished) {
    const progress = "approved";
    return { button: "finishAndContinue", short: "finish", status, progress };
  }
  const kept = !unchanged && status === SAVE_STATUS.SAVED;
  return {
    button: "saveChanges",
    short: "save",
    status: kept ? "draftKept" : status,
    progress: unchanged ? "unchanged" : "toSave",
  };
}

/** What can be done with all slides: undo, versions, language and finishing. */
export function EditorTopBar({
  view,
  projectId,
  finish,
  isStep,
}: Readonly<EditorTopBarProps>): React.ReactElement {
  const t = useTranslations("slideEditor.bar");
  const { editing } = view;
  const { server, slides, status } = editing;
  const approved = slides.filter((slide) => slide.approved).length;
  const texts = barTexts(finish, useSteadyStatus(status));
  return (
    <header className="flex flex-wrap items-center gap-x-2 border-b lg:flex-nowrap border-[var(--color-neon-card-border)] bg-bg-card px-2 py-1 lg:gap-x-3 lg:px-5 lg:py-2">
      <div
        className={cn(
          "flex min-w-0 items-center gap-3 max-lg:basis-[calc(100%-6rem)] lg:shrink-[2]",
          isStep ? "max-lg:pl-2" : "max-lg:pl-12",
        )}
      >
        {isStep ? null : (
          <BackLink projectId={projectId} unsaved={NOT_SAVED.has(status)} />
        )}
        <h1 className="truncate text-sm font-semibold lg:text-base">
          {stripInlineMarkup(server.title)}
        </h1>
      </div>
      <UndoButtons view={view} />
      <SaveSign status={texts.status} />
      <div className="ml-auto items-center gap-2 max-lg:contents lg:flex lg:shrink-0">
        <VersionsMenu projectId={projectId} onVersion={view.seeVersion} />
        <LanguageChoice view={view} />
        <span
          id={PROGRESS_ID}
          className="whitespace-nowrap text-sm text-text-muted max-lg:sr-only"
        >
          <SteadyWords
            all={finish.finished ? [t("unchanged"), t("toSave")] : []}
          >
            {t(texts.progress, { approved, count: slides.length })}
          </SteadyWords>
        </span>
        <NeonButton
          className={cn(
            "h-11 max-lg:order-1 max-lg:ml-auto lg:h-10",
            finish.finishing && AT_WORK,
          )}
          aria-describedby={PROGRESS_ID}
          disabled={!finish.ready || view.version !== null}
          loading={finish.finishing}
          onClick={finish.finish}
        >
          <span className="max-lg:sr-only">{t(texts.button)}</span>
          <span aria-hidden="true" className="lg:hidden">
            {t(texts.short)}
          </span>
        </NeonButton>
      </div>
    </header>
  );
}
