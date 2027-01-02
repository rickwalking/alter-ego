import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { SuggestedWordsProps, SuggestionProps } from "../types";
import { InlineText } from "./inline-text";

const BUTTON = "h-11 lg:h-9";

/** The words there are and the ones suggested, in one language. */
function SuggestedWords({
  words,
  language,
  named,
}: Readonly<SuggestedWordsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  return (
    <div className="flex flex-col gap-2 text-base lg:text-sm">
      {named ? (
        <p className="text-sm font-semibold lg:text-xs">
          {t(`languages.${language}`)}
        </p>
      ) : null}
      <p lang={language} className="text-text-muted">
        <span className="sr-only">{t("before")} </span>
        <del>
          <InlineText text={words.before} />
        </del>
      </p>
      <p lang={language}>
        <span className="sr-only">{t("after")} </span>
        <ins className="bg-neon-cyan-dim no-underline">
          <InlineText text={words.after} />
        </ins>
      </p>
    </div>
  );
}

/** What is suggested, in both languages when both change, to take or leave. */
export function WriterSuggestion({
  suggestion,
  language,
  otherLanguage,
  onUse,
  onKeep,
  onAgain,
}: Readonly<SuggestionProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  const { other } = suggestion;
  return (
    <div className="flex flex-col gap-3 rounded-md border border-neon-cyan p-3">
      <SuggestedWords
        words={suggestion}
        language={language}
        named={other !== null}
      />
      {other ? (
        <SuggestedWords words={other} language={other.language} named />
      ) : null}
      {!other && otherLanguage ? (
        <p className="text-sm text-text-muted lg:text-xs">
          {t(`otherStays.${otherLanguage}`)}
        </p>
      ) : null}
      <div className="flex flex-wrap gap-2">
        <NeonButton className={BUTTON} onClick={onUse}>
          {t(other ? "useBoth" : "use")}
        </NeonButton>
        <NeonButton variant="outline" className={BUTTON} onClick={onKeep}>
          {t("keep")}
        </NeonButton>
        <NeonButton variant="ghost" className={BUTTON} onClick={onAgain}>
          {t("again")}
        </NeonButton>
      </div>
    </div>
  );
}
