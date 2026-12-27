"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";
import { usePictureChoices } from "../hooks/use-pictures";
import type { PictureGroupProps, PictureListProps } from "../types-picture";

const SMALL = { width: 88, height: 110 };

/** The pictures of one carousel, or the person's photos. */
function Group({
  group: { title, pictures },
  chosen,
  busy,
  onChoose,
}: Readonly<PictureGroupProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const name = title ?? t("sources.photos");
  return (
    <section aria-label={name} className="flex flex-col gap-2">
      <h3 className="truncate text-sm font-semibold">{name}</h3>
      <ul className="grid grid-cols-4 gap-2 sm:grid-cols-5">
        {pictures.map((picture, at) => {
          const isChosen =
            chosen !== null && picture.name.endsWith(`/${chosen}`);
          return (
            <li key={picture.name}>
              <button
                type="button"
                disabled={busy}
                aria-pressed={isChosen}
                aria-label={t("picture", { number: at + 1 })}
                className={cn(
                  "block aspect-[4/5] w-full overflow-hidden rounded-md border-2 bg-bg-secondary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan disabled:opacity-50",
                  isChosen
                    ? "border-neon-cyan"
                    : "border-transparent hover:border-neon-cyan",
                )}
                onClick={() => onChoose(picture)}
              >
                <Image
                  src={picture.small}
                  alt=""
                  {...SMALL}
                  unoptimized
                  className="h-full w-full object-cover"
                />
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** The pictures of one place, a few carousels at a time. */
export function PictureList({
  projectId,
  source,
  chosen,
  busy,
  onChoose,
}: Readonly<PictureListProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const choices = usePictureChoices(projectId, source);
  const groups = choices.data?.pages.flatMap((page) => page.groups) ?? [];
  const isOver = choices.isSuccess && !choices.hasNextPage;
  return (
    <div className="flex flex-col gap-4">
      {choices.isError ? (
        <div role="alert" className="flex flex-col items-start gap-2 text-sm">
          <p>{t("notRead")}</p>
          <NeonButton variant="outline" onClick={() => void choices.refetch()}>
            {t("retry")}
          </NeonButton>
        </div>
      ) : null}
      {isOver && groups.length === 0 ? (
        <p className="text-sm text-text-muted">{t(`none.${source}`)}</p>
      ) : null}
      {groups.map((group) => (
        <Group
          key={group.pictures[0]?.carousel_id ?? source}
          group={group}
          chosen={chosen}
          busy={busy}
          onChoose={onChoose}
        />
      ))}
      {choices.isFetching ? <NeonSpinner /> : null}
      {choices.hasNextPage ? (
        <NeonButton
          variant="outline"
          className="h-11 lg:h-9"
          disabled={choices.isFetching}
          onClick={() => void choices.fetchNextPage()}
        >
          {t("more")}
        </NeonButton>
      ) : null}
    </div>
  );
}
