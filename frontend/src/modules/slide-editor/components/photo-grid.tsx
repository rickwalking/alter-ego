"use client";

import Image from "next/image";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { eachOnce } from "../lib/photo-prints";
import { PHOTO_SOURCES } from "../look-constants";
import type {
  FoundPhotoProps,
  PhotoGridProps,
  RightsNoteProps,
} from "../types-picture";

const SMALL = { width: 132, height: 165 };
const PUBLIC_DOMAIN = "Public domain";
const TITLE_SIGNS = /^File:|\.\w+$/g;

/** One photo with its author, its licence and the page that says so. */
function FoundPhotoItem({
  photo: { source, name: called, small, credit },
  disabled,
  onTake,
}: Readonly<FoundPhotoProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice.library");
  const { author, licence, page } = credit;
  const name = called.replace(TITLE_SIGNS, "");
  const library = PHOTO_SOURCES[source]?.name ?? source;
  return (
    <li className="flex min-w-0 flex-col gap-1 text-xs">
      <button
        type="button"
        disabled={disabled}
        aria-label={t("use", { title: name, author })}
        className="block aspect-[4/5] w-full overflow-hidden rounded-md border-2 border-transparent bg-bg-secondary hover:border-neon-cyan focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan disabled:cursor-not-allowed disabled:opacity-50"
        onClick={onTake}
      >
        <Image
          src={small}
          alt=""
          {...SMALL}
          unoptimized
          className="h-full w-full object-cover"
        />
      </button>
      <span className="truncate" title={author}>
        {author}
      </span>
      <span className="truncate text-text-muted" title={library}>
        {library}
      </span>
      <a
        href={page}
        target="_blank"
        rel="noopener noreferrer"
        aria-label={`${name}: ${t("details")}`}
        className="inline-flex min-h-11 items-start text-neon-cyan underline underline-offset-2 lg:min-h-6"
      >
        {licence === PUBLIC_DOMAIN ? t("publicDomain") : licence}
      </a>
    </li>
  );
}

/** What the licence does not cover, and in a company a yes to have understood it. */
export function RightsNote({
  asks,
  note,
  known,
  onKnown,
}: Readonly<RightsNoteProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice.library");
  if (!asks) {
    return <p>{t("person")}</p>;
  }
  return (
    <div>
      <p>{note ?? t("rights")}</p>
      <label className="flex min-h-11 items-center gap-2 font-semibold lg:min-h-9">
        <input
          type="checkbox"
          checked={known}
          className="size-5 shrink-0 accent-neon-cyan"
          onChange={({ target }) => onKnown(target.checked)}
        />
        {t("confirm")}
      </label>
    </div>
  );
}

/** The photos themselves, once the rights are clear. */
export function PhotoGrid({
  pages,
  busy,
  onTake,
}: Readonly<PhotoGridProps>): React.ReactElement | null {
  const [known, setKnown] = useState(false);
  const photos = eachOnce(pages.flatMap((page) => page.photos));
  const asks = pages.some((page) => page.asks_for_rights);
  if (photos.length === 0) {
    return null;
  }
  return (
    <>
      <RightsNote asks={asks} known={known} onKnown={setKnown} />
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
        {photos.map((photo) => (
          <FoundPhotoItem
            key={`${photo.source}:${photo.title}`}
            photo={photo}
            disabled={busy || (asks && !known)}
            onTake={() =>
              onTake({
                source: photo.source,
                title: photo.title,
                rightsKnown: known,
              })
            }
          />
        ))}
      </ul>
    </>
  );
}
