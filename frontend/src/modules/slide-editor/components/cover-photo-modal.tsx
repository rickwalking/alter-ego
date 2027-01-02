"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useKeepPicture } from "../hooks/use-pictures";
import { NEW_COVER, PHOTO_LIBRARY } from "../look-constants";
import type { CoverPhotoModalProps, CoverPhotoProps } from "../types-picture";
import { RightsNote } from "./photo-grid";
import { PhotoSearch } from "./photo-search";
import { PictureUpload } from "./picture-dialog";
import { PictureWindow } from "./picture-modal";

/** A photo to send, or one to find in the free libraries. */
function CoverPhoto({
  source,
  rights,
  onKept,
}: Readonly<CoverPhotoProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const [known, setKnown] = useState(false);
  const { busy, problem, send, take } = useKeepPicture({
    projectId: NEW_COVER,
    onKept,
  });
  return (
    <div className="flex flex-col gap-4 text-sm">
      {source === PHOTO_LIBRARY ? null : (
        <>
          <RightsNote asks note={rights} known={known} onKnown={setKnown} />
          <PictureUpload
            busy={busy}
            disabled={busy || !known}
            onSend={(file) => send({ file, rightsKnown: known })}
          />
        </>
      )}
      {problem === null ? null : (
        <p role="alert" className="text-neon-red">
          {t(problem === "failed" ? "coverFailed" : `problems.${problem}`)}
        </p>
      )}
      {source === PHOTO_LIBRARY ? (
        <PhotoSearch projectId={NEW_COVER} busy={busy} onTake={take} />
      ) : null}
    </div>
  );
}

/** The photo for the cover of a carousel that does not exist yet. */
export function CoverPhotoModal({
  title,
  open,
  onClose,
  onKept,
  ...photo
}: Readonly<CoverPhotoModalProps>): React.ReactElement {
  const keep: CoverPhotoProps["onKept"] = (kept) => {
    onClose();
    onKept(kept);
  };
  return (
    <PictureWindow
      title={title}
      open={open}
      size={photo.source === PHOTO_LIBRARY ? "wide" : "md"}
      onClose={onClose}
    >
      <CoverPhoto {...photo} onKept={keep} />
    </PictureWindow>
  );
}
