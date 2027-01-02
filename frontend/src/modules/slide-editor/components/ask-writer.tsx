"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { AgentFace, useAgentName } from "@/modules/studio-team";
import { WISHES } from "../constants";
import { otherLanguageOf } from "../lib/languages";
import { useAskWriter } from "../hooks/use-ask-writer";
import type { TextInPlaceProps } from "../types";
import { AskForm } from "./ask-form";
import { WriterSuggestion } from "./writer-suggestion";

const WRITER = "writing";

/** Ask whoever writes the slides for other words in one text. */
export function AskWriter({
  view,
  place,
}: Readonly<TextInPlaceProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  const name = useAgentName()(WRITER) ?? t("writer");
  const titleId = useId();
  const box = useRef<HTMLElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const [feedback, setFeedback] = useState("");
  const toField = useRef(false);
  const { asking, suggestion, problem, ask, use, forget } = useAskWriter({
    view,
    place,
  });
  const offered = suggestion !== null;
  const before = useRef(offered);

  useEffect(() => {
    if (before.current === offered) {
      return;
    }
    before.current = offered;
    (toField.current ? field.current : box.current)?.focus();
    toField.current = false;
  }, [offered]);

  return (
    <section
      ref={box}
      tabIndex={-1}
      aria-labelledby={titleId}
      className="flex flex-col gap-3 border-t border-[var(--color-neon-card-border)] pt-4 outline-none"
    >
      <div className="flex items-center gap-2.5">
        <AgentFace role={WRITER} name={name} />
        <h3 id={titleId} className="text-sm font-semibold">
          {t(offered ? "suggests" : "title", { name })}
        </h3>
      </div>
      {suggestion ? (
        <WriterSuggestion
          suggestion={suggestion}
          language={place.language}
          otherLanguage={otherLanguageOf(view.editing, place)}
          onUse={() => {
            use();
            setFeedback("");
          }}
          onKeep={forget}
          onAgain={() => {
            toField.current = true;
            forget();
          }}
        />
      ) : (
        <AskForm
          name={name}
          part={view.part}
          asking={asking}
          feedback={feedback}
          feedbackRef={field}
          onFeedback={setFeedback}
          onAsk={(wish) =>
            void ask(wish, wish === WISHES.OTHER ? feedback.trim() : "")
          }
          onWholeText={() => view.choose(place.path, null)}
        />
      )}
      <p role="status" className="sr-only">
        {asking ? t("asking", { name }) : ""}
      </p>
      {problem ? (
        <p role="alert" className="text-sm">
          {t(`problems.${problem}`, { name })}
        </p>
      ) : null}
    </section>
  );
}
