"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { AgentFace, useAgentName } from "@/modules/studio-team";
import { WISHES } from "../constants";
import { isClosed } from "../lib/slides";
import { otherLanguageOf } from "../lib/languages";
import { useAskWriter } from "../hooks/use-ask-writer";
import type { AskNewsProps, TextInPlaceProps } from "../types";
import { AskForm } from "./ask-form";
import { AskReopen } from "./ask-reopen";
import { WriterSuggestion } from "./writer-suggestion";

const WRITER = "writing";

/** That an answer is on its way, or why there is none. */
function AskNews({
  name,
  asking,
  problem,
}: Readonly<AskNewsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  return (
    <>
      <p role="status" className="sr-only">
        {asking ? t("asking", { name }) : ""}
      </p>
      {problem ? (
        <p role="alert" className="text-sm">
          {t(`problems.${problem}`, { name })}
        </p>
      ) : null}
    </>
  );
}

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
  const closed = !offered && isClosed(view.editing, view.slide);
  const before = useRef(offered);

  useEffect(() => {
    if (toField.current && field.current) {
      field.current.focus();
      toField.current = false;
    } else if (before.current !== offered) {
      box.current?.focus();
    }
    before.current = offered;
  }, [offered, closed]);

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
      {closed ? (
        <AskReopen
          name={name}
          onReopen={() => {
            toField.current = true;
            forget();
            view.editing.reopen(place.slide);
          }}
        />
      ) : null}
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
      ) : null}
      {suggestion || closed ? null : (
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
      <AskNews name={name} asking={asking} problem={closed ? null : problem} />
    </section>
  );
}
