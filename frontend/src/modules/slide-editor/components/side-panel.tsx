"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { SIDE_TABS } from "../constants";
import { PALETTE_ID } from "../look-constants";
import { isLoose } from "../lib/moves";
import { paletteOf } from "../lib/palette";
import type { SidePanelProps } from "../types";
import { Choice } from "./choice";
import { LookPanel } from "./look-panel";
import { MoveControls } from "./move-controls";
import { SlideChecks } from "./slide-checks";
import { TextList } from "./text-list";

/** The texts or the look of the slide on the page, and its checks. */
export function SidePanel({
  view,
  pixels,
}: Readonly<SidePanelProps>): React.ReactElement {
  const t = useTranslations("slideEditor.side");
  const names = useTranslations("slideEditor.move.parts");
  const { selected } = view;
  const [tab, setTab] = useState<string>(SIDE_TABS.TEXTS);
  const showsLook = tab === SIDE_TABS.LOOK && selected === null;
  const choose = (next: string): void => {
    setTab(next);
    view.select(null);
  };
  return (
    <aside className="flex flex-col gap-6 overflow-y-auto border-[var(--color-neon-card-border)] bg-bg-card p-4 max-lg:min-h-0 max-lg:flex-1 max-lg:border-t lg:w-[316px] lg:shrink-0 lg:border-l lg:p-5">
      <Choice
        label={t("label")}
        hideLabel
        value={showsLook ? SIDE_TABS.LOOK : SIDE_TABS.TEXTS}
        options={[
          { value: SIDE_TABS.TEXTS, label: t("texts") },
          { value: SIDE_TABS.LOOK, label: t("look") },
        ]}
        onChoose={choose}
      />
      <datalist id={PALETTE_ID}>
        {paletteOf(view.drawing, view.slides).map((color) => (
          <option key={color} value={color} />
        ))}
      </datalist>
      {isLoose(selected) ? (
        <section aria-labelledby="slide-editor-part">
          <h2 id="slide-editor-part" className="mb-3 text-base font-semibold">
            {names(selected)}
          </h2>
          <MoveControls view={view} part={selected} />
        </section>
      ) : null}
      {showsLook ? (
        <LookPanel key={view.slide.index} view={view} />
      ) : (
        <TextList view={view} pixels={pixels} />
      )}
      <SlideChecks view={view} />
    </aside>
  );
}
