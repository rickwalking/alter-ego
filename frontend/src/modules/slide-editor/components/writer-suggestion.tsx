import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { SuggestionProps } from "../types";
import { InlineText } from "./inline-text";

const BUTTON = "h-11 lg:h-9";

/** The words there are and the ones suggested, to take or leave. */
export function WriterSuggestion({
  suggestion,
  onUse,
  onKeep,
  onAgain,
}: Readonly<SuggestionProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  return (
    <div className="flex flex-col gap-3 rounded-md border border-neon-cyan p-3">
      <div className="flex flex-col gap-2 text-base lg:text-sm">
        <p className="text-text-muted">
          <span className="sr-only">{t("before")} </span>
          <del>
            <InlineText text={suggestion.before} />
          </del>
        </p>
        <p>
          <span className="sr-only">{t("after")} </span>
          <ins className="bg-neon-cyan-dim no-underline">
            <InlineText text={suggestion.after} />
          </ins>
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <NeonButton className={BUTTON} onClick={onUse}>
          {t("use")}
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
