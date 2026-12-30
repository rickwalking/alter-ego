"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { problemOf, useFoundPhotos } from "../hooks/use-pictures";
import { EVERY_SOURCE } from "../look-constants";
import type { FoundPhotosProps, PhotoSearchProps } from "../types-picture";
import { PhotoForm } from "./photo-form";
import { PhotoGrid } from "./photo-grid";
import { PhotoOrigins, SilentSources, SourceFilter } from "./photo-sources";
import { PictureSkeleton } from "./picture-skeleton";

/** Why no photo is shown: the search failed, or there is none. */
function NoPhotos({
  found,
  name,
}: Readonly<{
  found: ReturnType<typeof useFoundPhotos>;
  name: string;
}>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice");
  if (found.isError) {
    return (
      <div role="alert" className="flex flex-col items-start gap-2">
        <p>{t(`problems.${problemOf(found.error)}`)}</p>
        <NeonButton variant="outline" onClick={() => void found.refetch()}>
          {t("retry")}
        </NeonButton>
      </div>
    );
  }
  const isOver = found.isSuccess && !found.hasNextPage;
  return isOver &&
    found.data.pages.every((page) => page.photos.length === 0) ? (
    <p role="status" className="text-text-muted">
      {t("library.none", { name })}
    </p>
  ) : null;
}

/** The photos found for a name, more of them on request. */
function FoundPhotos({
  projectId,
  name,
  busy,
  onTake,
}: Readonly<FoundPhotosProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const language = useLocale();
  const [source, setSource] = useState<string>(EVERY_SOURCE);
  const asked = { projectId, name, language };
  const all = useFoundPhotos({ ...asked, source: EVERY_SOURCE });
  const found = useFoundPhotos({ ...asked, source });
  const sources = all.data?.pages[0]?.sources ?? [];
  const pages = found.data?.pages ?? [];
  return (
    <section
      aria-label={t("library.results", { name })}
      className="flex flex-col gap-3 text-sm"
    >
      <SourceFilter sources={sources} source={source} onChoose={setSource} />
      <NoPhotos found={found} name={name} />
      <SilentSources pages={pages} onAsk={setSource} />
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
      <PhotoOrigins pages={pages} />
    </section>
  );
}

/** Photos of others that may be used. */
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
