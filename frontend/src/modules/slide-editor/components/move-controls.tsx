"use client";

import { useTranslations } from "next-intl";
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  type LucideIcon,
} from "lucide-react";
import { NeonButton } from "@/components/atoms/neon-button";
import type { Move } from "@/schemas/slide-look";
import { WAYS } from "../move-constants";
import { isAdded, isPoint, moveOf, stepped, withMove } from "../lib/moves";
import type { MoveControlsProps, Way } from "../types-move";

const ARROWS: Record<Way, LucideIcon> = {
  ArrowLeft,
  ArrowUp,
  ArrowDown,
  ArrowRight,
};

/** Move a part without dragging, and put it back in its place. */
export function MoveControls({
  view,
  part,
}: Readonly<MoveControlsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.move");
  const { slide, editing, readOnly } = view;
  const move = moveOf(slide.look, part);
  const hasOwnPlace = !isAdded(part);
  const isMoved = move.x !== 0 || move.y !== 0;
  const go = (to: Move, control?: string): void =>
    editing.restyle({
      slide: slide.index,
      change: (before) => withMove(before, part, to),
      control,
    });
  return (
    <fieldset
      disabled={readOnly}
      className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-2"
    >
      <legend className="float-left mr-auto text-sm font-semibold">
        {t(hasOwnPlace && isPoint(part) ? "titlePoint" : "title")}
      </legend>
      <div className="flex items-center rounded-md border border-[var(--color-neon-card-border)]">
        {(Object.keys(WAYS) as Way[]).map((way) => {
          const Arrow = ARROWS[way];
          return (
            <button
              key={way}
              type="button"
              aria-label={t(`ways.${way}`)}
              title={t(`ways.${way}`)}
              className="flex h-11 min-w-11 items-center justify-center hover:bg-neon-cyan-dim disabled:opacity-40 lg:h-9 lg:min-w-9"
              onClick={(event) =>
                go(stepped(move, way, event.shiftKey), `move ${part}`)
              }
            >
              <Arrow className="size-4" aria-hidden="true" />
            </button>
          );
        })}
      </div>
      <p className="w-full text-sm text-text-muted">{t("hint")}</p>
      {hasOwnPlace && isMoved ? (
        <NeonButton
          variant="outline"
          className="h-11 w-full lg:h-9"
          onClick={() => go({ x: 0, y: 0 })}
        >
          {t("back")}
        </NeonButton>
      ) : null}
    </fieldset>
  );
}
