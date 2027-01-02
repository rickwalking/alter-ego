"use client";

import { useEffect, useId, useRef } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { STAGE } from "../constants";
import { holdsOf } from "../lib/holds";
import { pictureOf } from "../lib/pictures";
import { nextToApprove } from "../lib/slides";
import type { EditorPartProps, EditorView } from "../types";

/** What the approval of the slide waits for, with the slides that hold its picture. */
function useWaitsFor({ editing, pictures }: EditorPartProps["view"]): string {
  const t = useTranslations("slideEditor.stage");
  const locale = useLocale();
  const slides = holdsOf(editing, pictures).findings.flatMap((issue) =>
    issue.slide_index === null ? [] : [String(issue.slide_index)],
  );
  if (slides.length === 0) {
    return t("approveLater");
  }
  const named = new Intl.ListFormat(locale).format(slides);
  return t("approveHeld", { count: slides.length, slides: named });
}

/**
 * Approves the slide, and goes on to the next one that waits once it is saved. The page
 * stays when a check held the slide, or when the person went somewhere else meanwhile.
 */
function useApprove(view: EditorView): {
  approve: () => Promise<void>;
  button: React.RefObject<HTMLButtonElement | null>;
} {
  const latest = useRef(view);
  const button = useRef<HTMLButtonElement>(null);
  const goesOn = useRef(false);
  const { current } = view;
  useEffect(() => {
    latest.current = view;
  }, [view]);
  useEffect(() => {
    if (goesOn.current) {
      goesOn.current = false;
      button.current?.focus({ preventScroll: true });
    }
  }, [current]);
  const approve = async (): Promise<void> => {
    const { editing, slide } = view;
    editing.approve(slide.index);
    const saved = await editing.save();
    const now = latest.current;
    const next = nextToApprove(now.slides, slide.index);
    const isHere = now.slide.index === slide.index && now.slide.approved;
    const stays = !isHere || now.readOnly;
    if (!saved || editing.heldSlide() !== null || stays || next === null) {
      return;
    }
    goesOn.current = true;
    now.show(next);
  };
  return { approve, button };
}

/** Approve the slide on the page; a finished carousel is only saved. */
export function ApproveButton({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.stage");
  const waitsFor = useWaitsFor(view);
  const reason = useId();
  const { approve, button } = useApprove(view);
  const { slide, editing } = view;
  if (view.readOnly || editing.server.stage === STAGE.FINISHED) {
    return null;
  }
  if (slide.approved) {
    return (
      <p className="px-3 text-sm font-semibold text-neon-green">
        {t("approved")}
      </p>
    );
  }
  const noPicture = pictureOf(view, slide.index) !== null;
  return (
    <>
      <NeonButton
        ref={button}
        className="h-11 lg:h-10"
        disabled={noPicture}
        aria-describedby={noPicture ? reason : undefined}
        onClick={() => void approve()}
      >
        {t("approve")}
      </NeonButton>
      {noPicture ? (
        <p
          id={reason}
          className="basis-full text-center text-xs text-text-muted"
        >
          {waitsFor}
        </p>
      ) : null}
    </>
  );
}
