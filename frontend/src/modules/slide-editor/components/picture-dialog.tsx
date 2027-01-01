"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import { useKeepPicture } from "../hooks/use-pictures";
import {
  PHOTO_LIBRARY,
  PICTURE_PLACES,
  PICTURE_SOURCES,
  PICTURE_TYPES,
} from "../look-constants";
import type {
  PictureDialogProps,
  PicturePlaceName,
  PictureUploadProps,
} from "../types-picture";
import { Choice } from "./choice";
import { PhotoSearch } from "./photo-search";
import { PictureList } from "./picture-list";

/** Send a picture from the computer or the phone. */
export function PictureUpload({
  busy,
  disabled = busy,
  onSend,
}: Readonly<PictureUploadProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const hintId = useId();
  return (
    <div className="flex flex-col gap-1.5 text-sm lg:flex-row lg:items-center lg:gap-4">
      <label
        className={cn(
          "relative inline-flex min-h-11 w-fit shrink-0 items-center rounded-md border border-neon-cyan px-4 font-semibold text-neon-cyan focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-neon-cyan lg:min-h-9",
          disabled ? "opacity-50" : "cursor-pointer hover:bg-neon-cyan-dim",
        )}
      >
        {t(busy ? "sending" : "upload")}
        <input
          type="file"
          accept={PICTURE_TYPES}
          disabled={disabled}
          aria-describedby={hintId}
          className="sr-only"
          onChange={({ target }) => {
            const file = target.files?.[0];
            target.value = "";
            if (file) {
              onSend(file);
            }
          }}
        />
      </label>
      <p id={hintId} className="text-text-muted">
        {t("uploadHint")}
      </p>
    </div>
  );
}

/** Where a picture can come from, and the pictures there. */
export function PictureDialog({
  projectId,
  chosen,
  hint,
  ownPicturesOnly = false,
  onKept,
}: Readonly<PictureDialogProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const [source, setSource] = useState<PicturePlaceName>(PICTURE_PLACES[0]);
  const places = ownPicturesOnly ? PICTURE_SOURCES : PICTURE_PLACES;
  const { busy, problem, choose, send, take } = useKeepPicture({
    projectId,
    onKept,
  });
  return (
    <div className="flex flex-col gap-4 lg:h-full">
      <p className="text-sm text-text-muted">{hint ?? t("hint")}</p>
      <PictureUpload busy={busy} onSend={send} />
      <Choice
        label={t("from")}
        hideLabel
        value={source}
        options={places.map((value) => ({
          value,
          label: t(`sources.${value}`),
        }))}
        onChoose={setSource}
      />
      {problem === null ? null : (
        <p role="alert" className="text-sm text-neon-red">
          {t(`problems.${problem}`)}
        </p>
      )}
      <div
        key={source}
        aria-busy={busy}
        className="lg:min-h-0 lg:flex-1 lg:overflow-y-auto lg:p-1"
      >
        {source === PHOTO_LIBRARY ? (
          <PhotoSearch projectId={projectId} busy={busy} onTake={take} />
        ) : (
          <PictureList
            projectId={projectId}
            source={source}
            chosen={chosen}
            busy={busy}
            onChoose={choose}
          />
        )}
      </div>
    </div>
  );
}
