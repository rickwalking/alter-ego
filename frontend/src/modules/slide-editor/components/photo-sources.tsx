"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import {
  EVERY_SOURCE,
  OPENVERSE,
  PHOTO_SOURCES,
  PHOTOS_USED_UP,
} from "../look-constants";
import type { PhotoSourcesProps, SourceFilterProps } from "../types-picture";
import { Choice } from "./choice";

const nameOf = (source: string): string =>
  PHOTO_SOURCES[source]?.name ?? source;

/** Every library or only one; nothing to choose while there is one. */
export function SourceFilter({
  sources,
  source,
  onChoose,
}: Readonly<SourceFilterProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice.library");
  if (sources.length < 2) {
    return null;
  }
  return (
    <Choice
      label={t("from")}
      hideLabel
      value={source}
      options={[EVERY_SOURCE, ...sources].map((value) => ({
        value,
        label: PHOTO_SOURCES[value]?.name ?? t("all"),
      }))}
      onChoose={onChoose}
    />
  );
}

/** The libraries that gave nothing in the newest answer. */
export function SilentSources({
  pages,
  onAsk,
}: Readonly<PhotoSourcesProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice.library");
  const silent = pages.at(-1)?.silent ?? [];
  if (silent.length === 0) {
    return null;
  }
  const usedUp = silent.filter(({ why }) => why === PHOTOS_USED_UP);
  const failed = silent.filter(({ why }) => why !== PHOTOS_USED_UP);
  const names = (those: typeof silent): string =>
    those.map(({ source }) => nameOf(source)).join(", ");
  return (
    <div role="status" className="flex flex-col items-start gap-2">
      {failed.length === 0 ? null : (
        <p>{t("silent", { names: names(failed) })}</p>
      )}
      {failed.map(({ source }) => (
        <NeonButton
          key={source}
          variant="outline"
          className="h-11 lg:h-9"
          onClick={() => onAsk(source)}
        >
          {t("again", { name: nameOf(source) })}
        </NeonButton>
      ))}
      {usedUp.length === 0 ? null : (
        <p>{t("usedUp", { names: names(usedUp) })}</p>
      )}
    </div>
  );
}

/** Links to the libraries whose photos are shown, as some of them ask for. */
export function PhotoOrigins({
  pages,
}: Readonly<Pick<PhotoSourcesProps, "pages">>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice.library");
  const photos = pages.flatMap((page) => page.photos);
  const shown = Object.entries(PHOTO_SOURCES).filter(([source]) =>
    photos.some((photo) => photo.source === source),
  );
  if (shown.length === 0) {
    return null;
  }
  return (
    <div className="text-xs text-text-muted">
      <p className="flex flex-wrap items-center gap-x-3">
        {t("origins")}
        {shown.map(([source, { name, site }]) => (
          <a
            key={source}
            href={site}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-11 items-center text-neon-cyan underline underline-offset-2 lg:min-h-6"
          >
            {name}
          </a>
        ))}
      </p>
      {shown.some(([source]) => source === OPENVERSE) ? (
        <p>{t("openverse")}</p>
      ) : null}
    </div>
  );
}
