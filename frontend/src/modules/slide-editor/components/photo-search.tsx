"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { problemOf, useFoundPhotos } from "../hooks/use-pictures";
import type { FoundPhotosProps, PhotoSearchProps } from "../types-picture";
import { PhotoForm } from "./photo-form";
import { PhotoGrid } from "./photo-grid";
import { PictureSkeleton } from "./picture-skeleton";

/** The photos found for a name, more of them on request. */
function FoundPhotos({
  projectId,
  name,
  busy,
  onTake,
}: Readonly<FoundPhotosProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const found = useFoundPhotos(projectId, name);
  const pages = found.data?.pages ?? [];
  const isOver = found.isSuccess && !found.hasNextPage;
  return (
    <section
      aria-label={t("library.results", { name })}
      className="flex flex-col gap-3 text-sm"
    >
      {found.isError ? (
        <div role="alert" className="flex flex-col items-start gap-2">
          <p>{t(`problems.${problemOf(found.error)}`)}</p>
          <NeonButton variant="outline" onClick={() => void found.refetch()}>
            {t("retry")}
          </NeonButton>
        </div>
      ) : null}
      {isOver && pages.every((page) => page.photos.length === 0) ? (
        <p role="status" className="text-text-muted">
          {t("library.none", { name })}
        </p>
      ) : null}
      <PhotoGrid pages={pages} busy={busy} onTake={onTake} />
      {found.isFetching ? (
        <PictureSkeleton label={t("library.searching", { name })} />
      ) : null}
      {found.hasNextPage ? (
        <NeonButton
          variant="outline"
          className="h-11 lg:h-9"
          disabled={found.isFetching}
          onClick={() => void found.fetchNextPage()}
        >
          {t("library.more")}
        </NeonButton>
      ) : null}
    </section>
  );
}

/** Photos of real people and places that may be used. */
export function PhotoSearch(
  props: Readonly<PhotoSearchProps>,
): React.ReactElement {
  const [name, setName] = useState<string | null>(null);
  return (
    <div className="flex flex-col gap-4">
      <PhotoForm onSearch={setName} />
      {name === null ? null : <FoundPhotos key={name} {...props} name={name} />}
    </div>
  );
}
