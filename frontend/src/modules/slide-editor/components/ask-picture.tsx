"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";
import { AgentFace, useAgentName } from "@/modules/studio-team";
import { useAskedPictures, useSlideRequest } from "../hooks/use-asked-pictures";
import { takesPictures } from "../lib/pictures";
import { DESIGNER, NEW_PLACE } from "../look-constants";
import type { AskingProps, PicturePickerProps } from "../types-picture";
import { AskPictureForm } from "./ask-picture-form";
import { PictureNews } from "./picture-offer";

/** The wish for this slide, or what came of it. */
function Asking({
  view,
  backdrop,
  onChange,
  asked,
  asking,
}: Readonly<AskingProps>): React.ReactElement {
  const t = useTranslations("slideEditor.askPicture");
  const name = useAgentName()(DESIGNER) ?? t("designer");
  const titleId = useId();
  const [open, setOpen] = useState(false);
  const slide = view.slide.index;
  const { picture: shown } = backdrop;
  const news = useSlideRequest(asked, slide, shown);
  const { request } = news;
  const goOn = (toForm: boolean): void => {
    news.settle();
    setOpen(toForm);
  };

  if (request === null && !open) {
    return (
      <NeonButton
        variant="outline"
        className="h-11 lg:h-9"
        onClick={() => setOpen(true)}
      >
        {t("open")}
      </NeonButton>
    );
  }
  return (
    <section aria-labelledby={titleId} className="flex flex-col gap-3">
      <div className="flex items-center gap-2.5">
        <AgentFace role={DESIGNER} name={name} />
        <h3 id={titleId} className="text-sm font-semibold">
          {t("title", { name })}
        </h3>
      </div>
      <div role="status">
        {request === null ? null : (
          <PictureNews
            request={request}
            underWay={news.underWay}
            name={name}
            onUse={(picture) => onChange({ ...NEW_PLACE, picture })}
            onAgain={() => goOn(true)}
          />
        )}
      </div>
      {news.takesWish ? (
        <AskPictureForm
          key={news.wish}
          name={name}
          wish={news.wish}
          style={news.style}
          left={asked.left}
          sending={asking.sending}
          onAsk={(wish, chosen) => {
            const wanted = { slide, wish, style: chosen, picture: shown };
            void asking.ask(wanted).then((taken) => setOpen(!taken));
          }}
          onCancel={() => goOn(false)}
        />
      ) : null}
      {asking.refused === null ? null : (
        <p role="alert" className="text-sm">
          {t(`problems.${asking.refused}`)}
        </p>
      )}
    </section>
  );
}

/** Reads what was asked for, and says so when that is not possible. */
function AskedPicture(
  props: Readonly<PicturePickerProps>,
): React.ReactElement | null {
  const t = useTranslations("slideEditor.askPicture");
  const asking = useAskedPictures(props.view.projectId);
  if (asking.unread) {
    return (
      <div role="alert" className="flex flex-col items-start gap-2 text-sm">
        <p>{t("unread")}</p>
        <NeonButton variant="outline" onClick={asking.readAgain}>
          {t("retry")}
        </NeonButton>
      </div>
    );
  }
  if (asking.asked === undefined) {
    return (
      <div role="status">
        <span className="sr-only">{t("loading")}</span>
        <NeonSkeleton className={cn("h-11 lg:h-9", SKELETON_SHADE)} />
      </div>
    );
  }
  return <Asking {...props} asked={asking.asked} asking={asking} />;
}

/** A new picture for this slide, where its template has a place for one. */
export function AskPicture(
  props: Readonly<PicturePickerProps>,
): React.ReactElement | null {
  return takesPictures(props.view) ? <AskedPicture {...props} /> : null;
}
