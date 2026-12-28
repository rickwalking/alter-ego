"use client";

import { useRef, useState } from "react";
import Image from "next/image";
import { useTranslations } from "next-intl";
import { API_ENDPOINTS } from "@/constants/api";
import { PICTURE_WIDTHS } from "@/constants/pictures";
import { smallPicture } from "@/lib/carousel-media-url";
import { BG_CARD, NEON_CYAN, TEXT_DIM } from "@/constants/neon";
import { useSavedCoverFocus } from "@/modules/publishing/distribution/hooks/use-saved-cover-focus";
import { useSavedCoverHiding } from "@/modules/publishing/distribution/hooks/use-saved-cover-hiding";
import { useHideSavedCover } from "@/modules/publishing/distribution/hooks/use-saved-covers";
import type {
  SavedCoverCardProps,
  SavedCoverLibraryProps,
  SavedCoverStatusProps,
} from "./types";

const PAGE_SIZE = 12;
const THUMB_WIDTH = 72;
const THUMB_HEIGHT = 90;
const IDLE_BORDER = "1px solid rgb(var(--rgb-fg) / 0.08)";
const FOCUS_RING =
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";

/** One cover: the picture chooses it, "Hide" takes it out of the choices. */
function SavedCoverCard({
  cover,
  number,
  selected,
  disabled,
  focus,
  onChoose,
  onHide,
}: Readonly<SavedCoverCardProps>): React.ReactElement {
  const t = useTranslations("publish.savedCovers");
  const uses = t("uses", { count: cover.uses });
  return (
    <div className="flex w-[76px] flex-col items-center gap-1">
      <button
        type="button"
        role="radio"
        data-saved-cover={cover.asset_id}
        tabIndex={focus.tabStopId === cover.asset_id ? 0 : -1}
        onFocus={() => focus.onVisit(cover.asset_id)}
        aria-checked={selected}
        aria-label={`${t("label", { number })}: ${uses}`}
        disabled={disabled}
        onClick={() => onChoose(cover.asset_id)}
        className={FOCUS_RING}
        style={{
          width: `${THUMB_WIDTH}px`,
          height: `${THUMB_HEIGHT}px`,
          borderRadius: "6px",
          background: BG_CARD,
          border: selected ? `2px solid ${NEON_CYAN}` : IDLE_BORDER,
          padding: 0,
          overflow: "hidden",
          cursor: disabled ? "wait" : "pointer",
        }}
      >
        <Image
          src={smallPicture(
            API_ENDPOINTS.SAVED_COVER_IMAGE(cover.asset_id),
            PICTURE_WIDTHS.THUMB,
          )}
          alt=""
          width={THUMB_WIDTH}
          height={THUMB_HEIGHT}
          loading="lazy"
          className="h-full w-full object-cover"
          unoptimized
        />
      </button>
      <span
        aria-hidden="true"
        className="text-center text-[11px]"
        style={{ color: selected ? NEON_CYAN : TEXT_DIM }}
      >
        {uses}
      </span>
      <button
        type="button"
        aria-label={t("hideLabel", { number })}
        data-saved-cover-hide={cover.asset_id}
        disabled={disabled}
        onClick={() => onHide(cover.asset_id)}
        className={`min-h-6 px-1 text-[11px] underline ${FOCUS_RING}`}
        style={{ color: TEXT_DIM }}
      >
        {t("hide")}
      </button>
    </div>
  );
}

/** "Cover hidden" with its undo, or why the change did not go through. */
function SavedCoverStatus({
  hiding,
}: Readonly<SavedCoverStatusProps>): React.ReactElement {
  const t = useTranslations("publish.savedCovers");
  return (
    <div className="mt-2 text-xs" aria-live="polite">
      {hiding.failed && (
        <p role="alert" className="text-red-400">
          {t("hideFailed")}
        </p>
      )}
      {hiding.hiddenId !== null && (
        <p role="status" style={{ color: TEXT_DIM }}>
          {t("hidden")}{" "}
          <button
            type="button"
            data-saved-cover-undo
            className={`underline ${FOCUS_RING}`}
            disabled={hiding.pending}
            onClick={hiding.undo}
          >
            {t("undo")}
          </button>
        </p>
      )}
    </div>
  );
}

/**
 * The saved covers as a radio group of thumbnails, a page at a time, each with
 * how many carousels use it and a "Hide" that can be undone. The arrow keys move
 * between the covers; Enter or Space chooses one.
 */
export function SavedCoverLibrary({
  covers,
  selectedId,
  disabled,
  onChoose,
  onHidden,
}: Readonly<SavedCoverLibraryProps>): React.ReactElement {
  const t = useTranslations("publish.savedCovers");
  const [shown, setShown] = useState(PAGE_SIZE);
  const change = useHideSavedCover();
  const page = covers.slice(0, shown);
  const areaRef = useRef<HTMLDivElement>(null);
  const focus = useSavedCoverFocus(areaRef, {
    ids: page.map((cover) => cover.asset_id),
    selectedId,
    settling: change.isPending,
  });
  const hiding = useSavedCoverHiding({
    change,
    focusAfter: focus.focusAfter,
    onHidden,
  });
  const left = covers.length - shown;
  return (
    <div ref={areaRef} onFocus={() => focus.focusAfter(null)}>
      <div
        role="radiogroup"
        aria-label={t("title")}
        onKeyDown={focus.onKeyDown}
        className="flex flex-wrap gap-3"
      >
        {page.map((cover, index) => (
          <SavedCoverCard
            key={cover.asset_id}
            cover={cover}
            number={index + 1}
            selected={cover.asset_id === selectedId}
            disabled={disabled || hiding.pending}
            focus={focus}
            onChoose={onChoose}
            onHide={hiding.hide}
          />
        ))}
      </div>
      {left > 0 && (
        <button
          type="button"
          onClick={() => setShown((count) => count + PAGE_SIZE)}
          className={`mt-3 rounded border border-white/20 px-3 py-1 text-xs ${FOCUS_RING}`}
        >
          {t("more", { count: left })}
        </button>
      )}
      <SavedCoverStatus hiding={hiding} />
    </div>
  );
}
