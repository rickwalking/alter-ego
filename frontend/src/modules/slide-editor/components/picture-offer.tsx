"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import type {
  PictureAnswerProps,
  PictureNewsProps,
  PictureOfferProps,
} from "../types-picture";
import { knownProblem } from "../hooks/use-asked-pictures";

const SMALL = { width: 176, height: 220 };

/** The new picture, what was left out of it, and a way to put it on the slide. */
function PictureOffer({
  request: { picture, small, said },
  name,
  onUse,
  onAgain,
}: Readonly<PictureOfferProps>): React.ReactElement {
  const t = useTranslations("slideEditor.askPicture");
  return (
    <div className="flex flex-col gap-3 text-sm">
      <p>{t("ready", { name })}</p>
      {small === null ? null : (
        <Image
          src={small}
          alt={t("preview")}
          {...SMALL}
          unoptimized
          className="aspect-[4/5] w-44 rounded-md object-cover"
        />
      )}
      {said === "" ? null : <p className="break-words">{said}</p>}
      <div className="flex flex-wrap gap-2">
        <NeonButton
          className="h-11 lg:h-9"
          disabled={picture === null}
          onClick={() => {
            if (picture !== null) {
              onUse(picture);
            }
          }}
        >
          {t("use")}
        </NeonButton>
        <NeonButton variant="ghost" className="h-11 lg:h-9" onClick={onAgain}>
          {t("again")}
        </NeonButton>
      </div>
      <p className="text-text-muted">{t("undo")}</p>
    </div>
  );
}

/** Why there is no picture: a question to the person, or what went wrong. */
function PictureAnswer({
  request: { said, problem },
  name,
}: Readonly<PictureAnswerProps>): React.ReactElement {
  const t = useTranslations("slideEditor.askPicture");
  return (
    <div className="text-sm">
      {said === "" ? null : (
        <>
          <p className="font-semibold">{t("asks", { name })}</p>
          <p className="break-words">{said}</p>
        </>
      )}
      {problem === null ? null : (
        <p>{t(`problems.${knownProblem(problem)}`)}</p>
      )}
    </div>
  );
}

/** How far the wish is, and what came of it. */
export function PictureNews({
  underWay,
  ...offer
}: Readonly<PictureNewsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.askPicture");
  const { request, name } = offer;
  if (underWay) {
    const step = request.state === "reading" ? "reading" : "drawing";
    return (
      <div className="flex items-center gap-3 text-sm">
        <NeonSpinner size="sm" role="presentation" className="shrink-0" />
        <p>{t(step, { name })}</p>
      </div>
    );
  }
  return request.state === "ready" ? (
    <PictureOffer {...offer} />
  ) : (
    <PictureAnswer request={request} name={name} />
  );
}
